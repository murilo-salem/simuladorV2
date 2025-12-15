#!/usr/bin/env python3
"""
Simulador de Cache L1 - Organização de Computadores
Implementa classificação de misses conforme Hill & Smith (1989)
"""

import sys
import random
import struct
from typing import List, Tuple, Dict, Optional, Set
from collections import deque

class CacheBlock:
    """Representa um bloco individual na cache."""
    def __init__(self):
        self.valid = False
        self.tag = 0
        
class CacheSet:
    """Representa um conjunto na cache."""
    def __init__(self, associativity: int):
        self.blocks = [CacheBlock() for _ in range(associativity)]
        # Para implementação LRU
        self.lru_queue = deque(maxlen=associativity)

class Cache:
    """Implementa uma cache L1 com estatísticas detalhadas."""
    def __init__(self, num_sets: int, block_size: int, associativity: int, name: str):
        self.num_sets = num_sets
        self.block_size = block_size
        self.associativity = associativity
        self.name = name
        
        # Estatísticas
        self.total_accesses = 0
        self.hits = 0
        self.misses = 0
        self.compulsory_misses = 0
        self.capacity_misses = 0
        self.conflict_misses = 0
        
        # Estrutura da cache
        self.sets = [CacheSet(associativity) for _ in range(num_sets)]
        
        # Para rastrear misses compulsórios
        self.accessed_blocks = set()
        
        # Cálculo dos bits (assume endereço de 32 bits)
        self.offset_bits = (block_size - 1).bit_length()
        self.index_bits = (num_sets - 1).bit_length()
        self.tag_bits = 32 - self.offset_bits - self.index_bits
        
        # Verificar se as potências de 2 são válidas
        if not self.is_power_of_two(block_size):
            print(f"Aviso: Tamanho do bloco ({block_size}) não é potência de 2.")
        if not self.is_power_of_two(num_sets):
            print(f"Aviso: Número de conjuntos ({num_sets}) não é potência de 2.")
    
    def is_power_of_two(self, n: int) -> bool:
        """Verifica se um número é potência de 2."""
        return n > 0 and (n & (n - 1)) == 0
    
    def get_address_components(self, address: int) -> Tuple[int, int, int]:
        """Extrai tag, índice e offset do endereço de 32 bits."""
        offset = address & ((1 << self.offset_bits) - 1)
        index = (address >> self.offset_bits) & ((1 << self.index_bits) - 1)
        tag = address >> (self.offset_bits + self.index_bits)
        return tag, index, offset
    
    def access(self, address: int) -> bool:
        """Acessa a cache e retorna True se hit, False se miss."""
        self.total_accesses += 1
        
        tag, index, offset = self.get_address_components(address)
        cache_set = self.sets[index]
        block_addr = address >> self.offset_bits  # Endereço do bloco
        
        # Verifica se é hit
        for i, block in enumerate(cache_set.blocks):
            if block.valid and block.tag == tag:
                self.hits += 1
                # Atualiza LRU
                if i in cache_set.lru_queue:
                    cache_set.lru_queue.remove(i)
                cache_set.lru_queue.appendleft(i)
                return True
        
        # É um miss
        self.misses += 1
        
        # Identifica o tipo de miss (compulsório primeiro)
        if block_addr not in self.accessed_blocks:
            self.compulsory_misses += 1
            self.accessed_blocks.add(block_addr)
            # Para misses compulsórios, não classificamos ainda como capacity/conflict
            # A classificação completa será feita posteriomente
            miss_type = "compulsory"
        else:
            # Será classificado posteriormente como capacity ou conflict
            miss_type = "to_be_classified"
        
        # Substituição usando política LRU
        self.replace_block_lru(cache_set, tag, index)
        
        return False
    
    def replace_block_lru(self, cache_set: CacheSet, tag: int, set_index: int):
        """Substitui um bloco na cache usando política LRU."""
        # Procura por bloco inválido primeiro
        for i, block in enumerate(cache_set.blocks):
            if not block.valid:
                block.valid = True
                block.tag = tag
                cache_set.lru_queue.appendleft(i)
                return
        
        # Se todos válidos, remove o menos recentemente usado
        if cache_set.lru_queue:
            victim_idx = cache_set.lru_queue.pop()
        else:
            # Se a fila LRU estiver vazia, escolhe aleatoriamente
            victim_idx = random.randint(0, self.associativity - 1)
        
        cache_set.blocks[victim_idx].tag = tag
        cache_set.lru_queue.appendleft(victim_idx)
    
    def classify_misses(self, fully_assoc_misses: int):
        """
        Classifica os misses não-compulsórios em capacity e conflict.
        
        Args:
            fully_assoc_misses: Número de misses em uma cache totalmente associativa
                                do mesmo tamanho total.
        """
        # Total de misses não-compulsórios
        non_compulsory_misses = self.misses - self.compulsory_misses
        
        # Misses de capacity = misses na cache totalmente associativa - misses compulsórios
        self.capacity_misses = fully_assoc_misses - self.compulsory_misses
        
        # Garante que capacity_misses não seja negativo
        if self.capacity_misses < 0:
            self.capacity_misses = 0
        
        # Misses de conflito = misses totais - misses compulsórios - misses de capacidade
        self.conflict_misses = non_compulsory_misses - self.capacity_misses
        
        # Garante que conflict_misses não seja negativo
        if self.conflict_misses < 0:
            self.conflict_misses = 0
    
    def get_statistics(self) -> Dict:
        """Retorna as estatísticas da cache."""
        hit_ratio = (self.hits / self.total_accesses * 100) if self.total_accesses > 0 else 0
        miss_ratio = (self.misses / self.total_accesses * 100) if self.total_accesses > 0 else 0
        
        return {
            'name': self.name,
            'total_accesses': self.total_accesses,
            'hits': self.hits,
            'misses': self.misses,
            'compulsory_misses': self.compulsory_misses,
            'capacity_misses': self.capacity_misses,
            'conflict_misses': self.conflict_misses,
            'hit_ratio': hit_ratio,
            'miss_ratio': miss_ratio,
            'total_size': self.num_sets * self.block_size * self.associativity
        }

class FullyAssociativeCache:
    """
    Implementa uma cache totalmente associativa para referência.
    Usada para calcular capacity misses.
    """
    def __init__(self, total_blocks: int, block_size: int):
        self.total_blocks = total_blocks
        self.block_size = block_size
        self.blocks = {}  # Dicionário para mapear tags -> LRU counter
        self.lru_counter = 0
        self.misses = 0
        self.hits = 0
        self.total_accesses = 0
        
        # Para rastrear misses compulsórios
        self.accessed_blocks = set()
    
    def access(self, address: int):
        """Acessa a cache totalmente associativa."""
        self.total_accesses += 1
        block_addr = address // self.block_size
        
        if block_addr in self.blocks:
            # Hit - atualiza LRU
            self.hits += 1
            self.blocks[block_addr] = self.lru_counter
            self.lru_counter += 1
        else:
            # Miss
            self.misses += 1
            
            # Verifica se é miss compulsório
            if block_addr not in self.accessed_blocks:
                self.accessed_blocks.add(block_addr)
            
            # Se a cache está cheia, remove o menos recentemente usado
            if len(self.blocks) >= self.total_blocks:
                # Encontra o bloco com o menor valor LRU
                lru_block = min(self.blocks.items(), key=lambda x: x[1])[0]
                del self.blocks[lru_block]
            
            # Adiciona o novo bloco
            self.blocks[block_addr] = self.lru_counter
            self.lru_counter += 1

class CacheSimulator:
    """Simulador principal que gerencia uma ou duas caches com análise detalhada."""
    def __init__(self, 
                 num_sets: int, 
                 block_size: int, 
                 associativity: int):
        """Inicializa simulador com cache unificada."""
        self.unified_cache = Cache(num_sets, block_size, associativity, "Unified Cache")
        self.unified_fa_cache = FullyAssociativeCache(
            num_sets * associativity, block_size
        )
        self.split_mode = False
    
    @classmethod
    def create_split(cls,
                     i_num_sets: int, i_block_size: int, i_associativity: int,
                     d_num_sets: int, d_block_size: int, d_associativity: int):
        """Cria um simulador em modo split."""
        simulator = cls(1, 1, 1)  # Valores temporários
        simulator.split_mode = True
        simulator.instruction_cache = Cache(i_num_sets, i_block_size, i_associativity, "I-Cache")
        simulator.data_cache = Cache(d_num_sets, d_block_size, d_associativity, "D-Cache")
        
        # Caches totalmente associativas para referência
        simulator.instruction_fa_cache = FullyAssociativeCache(
            i_num_sets * i_associativity, i_block_size
        )
        simulator.data_fa_cache = FullyAssociativeCache(
            d_num_sets * d_associativity, d_block_size
        )
        
        del simulator.unified_cache
        del simulator.unified_fa_cache
        return simulator
    
    def process_trace(self, trace_file: str):
        """Processa o arquivo de trace binário."""
        try:
            with open(trace_file, 'rb') as f:
                while True:
                    # Lê o tipo de acesso (1 byte)
                    access_type_bytes = f.read(1)
                    if not access_type_bytes:
                        break
                    
                    access_type = struct.unpack('B', access_type_bytes)[0]
                    
                    # Lê o endereço (4 bytes - 32 bits)
                    address_bytes = f.read(4)
                    if len(address_bytes) < 4:
                        break
                    
                    address = struct.unpack('I', address_bytes)[0]
                    
                    # Processa o acesso conforme o modo
                    if self.split_mode:
                        if access_type == 2:  # Instrução (2)
                            self.instruction_cache.access(address)
                            self.instruction_fa_cache.access(address)
                        else:  # Dados (0=read, 1=write)
                            self.data_cache.access(address)
                            self.data_fa_cache.access(address)
                    else:
                        # Cache unificada: processa todos os acessos
                        self.unified_cache.access(address)
                        self.unified_fa_cache.access(address)
                        
        except FileNotFoundError:
            print(f"Erro: Arquivo '{trace_file}' não encontrado.")
            sys.exit(1)
        except Exception as e:
            print(f"Erro ao processar arquivo: {e}")
            sys.exit(1)
        
        # Classifica os misses após processar todo o trace
        self.classify_misses()
    
    def classify_misses(self):
        """Classifica os misses em capacity e conflict."""
        if self.split_mode:
            self.instruction_cache.classify_misses(self.instruction_fa_cache.misses)
            self.data_cache.classify_misses(self.data_fa_cache.misses)
        else:
            self.unified_cache.classify_misses(self.unified_fa_cache.misses)
    
    def print_statistics(self):
        """Imprime as estatísticas detalhadas da simulação."""
        print("=" * 80)
        print("RELATÓRIO DE ESTATÍSTICAS DO SIMULADOR DE CACHE")
        print("Classificação de misses conforme Hill & Smith (1989)")
        print("=" * 80)
        
        if self.split_mode:
            caches = [
                (self.instruction_cache, self.instruction_fa_cache, "I-Cache"),
                (self.data_cache, self.data_fa_cache, "D-Cache")
            ]
            print(f"\nModo: Split Cache (I-Cache e D-Cache separadas)")
            total_accesses = sum(cache[0].total_accesses for cache in caches)
            print(f"Acessos totais combinados: {total_accesses}")
        else:
            caches = [(self.unified_cache, self.unified_fa_cache, "Unified Cache")]
            print(f"\nModo: Unified Cache")
        
        for cache, fa_cache, cache_name in caches:
            stats = cache.get_statistics()
            print(f"\n{'='*60}")
            print(f"{stats['name']}:")
            print(f"{'='*60}")
            print(f"\nConfiguração:")
            print(f"  • Conjuntos: {cache.num_sets}")
            print(f"  • Tamanho do bloco: {cache.block_size} bytes")
            print(f"  • Associatividade: {cache.associativity}")
            print(f"  • Tamanho total: {stats['total_size']} bytes")
            
            print(f"\nEstatísticas de Acesso:")
            print(f"  • Total de acessos: {stats['total_accesses']}")
            print(f"  • Hits: {stats['hits']} ({stats['hit_ratio']:.2f}%)")
            print(f"  • Misses: {stats['misses']} ({stats['miss_ratio']:.2f}%)")
            
            print(f"\nClassificação de Misses (Hill & Smith, 1989):")
            print(f"  • Compulsory Misses: {stats['compulsory_misses']} "
                  f"({stats['compulsory_misses']/stats['total_accesses']*100:.2f}%)")
            print(f"  • Capacity Misses: {stats['capacity_misses']} "
                  f"({stats['capacity_misses']/stats['total_accesses']*100:.2f}%)")
            print(f"  • Conflict Misses: {stats['conflict_misses']} "
                  f"({stats['conflict_misses']/stats['total_accesses']*100:.2f}%)")
            
            # Validação: a soma deve ser igual ao total de misses
            total_classified = (stats['compulsory_misses'] + 
                              stats['capacity_misses'] + 
                              stats['conflict_misses'])
            if total_classified == stats['misses']:
                print(f"  ✓ Soma verificada: {total_classified} = {stats['misses']}")
            else:
                print(f"  ⚠️  Soma discrepante: {total_classified} ≠ {stats['misses']}")
            
            # Referência da cache totalmente associativa
            print(f"\nReferência (Cache Totalmente Associativa):")
            print(f"  • Misses na FA Cache: {fa_cache.misses}")
            print(f"  • Hits na FA Cache: {fa_cache.hits}")
            if fa_cache.total_accesses > 0:
                fa_miss_ratio = fa_cache.misses / fa_cache.total_accesses * 100
                print(f"  • Miss Ratio FA: {fa_miss_ratio:.2f}%")
        
        if self.split_mode:
            # Estatísticas combinadas
            total_hits = self.instruction_cache.hits + self.data_cache.hits
            total_misses = self.instruction_cache.misses + self.data_cache.misses
            total_accesses = total_hits + total_misses
            
            if total_accesses > 0:
                print(f"\n{'='*60}")
                print("Estatísticas Combinadas (I-Cache + D-Cache):")
                print(f"{'='*60}")
                print(f"  • Hit Ratio combinado: {(total_hits/total_accesses*100):.2f}%")
                print(f"  • Miss Ratio combinado: {(total_misses/total_accesses*100):.2f}%")
        
        print(f"\n{'='*80}")

def parse_cache_config(config_str: str) -> Tuple[int, int, int]:
    """Parse uma string no formato 'nsets:bsize:assoc'."""
    try:
        parts = config_str.split(':')
        if len(parts) != 3:
            raise ValueError(f"Formato inválido: {config_str}")
        
        num_sets = int(parts[0])
        block_size = int(parts[1])
        associativity = int(parts[2])
        
        if num_sets <= 0 or block_size <= 0 or associativity <= 0:
            raise ValueError("Valores devem ser positivos")
        
        return num_sets, block_size, associativity
    except ValueError as e:
        raise ValueError(f"Erro ao processar configuração '{config_str}': {e}")

def print_usage():
    """Imprime instruções de uso do programa."""
    print("\n" + "=" * 70)
    print("SIMULADOR DE CACHE L1 com Classificação de Misses")
    print("Implementação baseada em: M. D. Hill and A. J. Smith,")
    print("'Evaluating associativity in CPU caches,' IEEE Trans. Comput., 1989")
    print("=" * 70)
    print("\nUso:")
    print("  1. Cache unificada:")
    print("     cache_simulator <nsets>:<bsize>:<assoc> <arquivo_trace>")
    print("\n  2. Cache split (separada para instruções e dados):")
    print("     cache_simulator <nsets_i>:<bsize_i>:<assoc_i> <nsets_d>:<bsize_d>:<assoc_d> <arquivo_trace>")
    
    print("\nParâmetros:")
    print("  <nsets>  : Número de conjuntos na cache (potência de 2 recomendado)")
    print("  <bsize>  : Tamanho do bloco em bytes (potência de 2 recomendado)")
    print("  <assoc>  : Associatividade (1=mapeamento direto)")
    print("  <arquivo_trace>: Arquivo binário com trace de acessos")
    
    print("\nExemplos:")
    print("  cache_simulator 1024:4:1 trace.bin")
    print("  cache_simulator 512:4:2 trace.bin")
    print("  cache_simulator 1024:4:1 512:8:2 trace.bin")
    print("=" * 70)

def main():
    """Função principal do programa."""
    if len(sys.argv) < 3 or len(sys.argv) > 4:
        print_usage()
        sys.exit(1)
    
    try:
        if len(sys.argv) == 3:
            # Modo cache unificada
            config_str = sys.argv[1]
            trace_file = sys.argv[2]
            
            print(f"\nConfigurando cache unificada...")
            num_sets, block_size, associativity = parse_cache_config(config_str)
            
            print(f"Parâmetros da cache:")
            print(f"  • Conjuntos: {num_sets}")
            print(f"  • Tamanho do bloco: {block_size} bytes")
            print(f"  • Associatividade: {associativity}")
            print(f"  • Arquivo de trace: {trace_file}")
            
            simulator = CacheSimulator(num_sets, block_size, associativity)
            
        elif len(sys.argv) == 4:
            # Modo cache split
            i_config_str = sys.argv[1]
            d_config_str = sys.argv[2]
            trace_file = sys.argv[3]
            
            print(f"\nConfigurando cache split...")
            i_sets, i_bsize, i_assoc = parse_cache_config(i_config_str)
            d_sets, d_bsize, d_assoc = parse_cache_config(d_config_str)
            
            print(f"Parâmetros da I-Cache (instruções):")
            print(f"  • Conjuntos: {i_sets}")
            print(f"  • Tamanho do bloco: {i_bsize} bytes")
            print(f"  • Associatividade: {i_assoc}")
            
            print(f"\nParâmetros da D-Cache (dados):")
            print(f"  • Conjuntos: {d_sets}")
            print(f"  • Tamanho do bloco: {d_bsize} bytes")
            print(f"  • Associatividade: {d_assoc}")
            
            print(f"\nArquivo de trace: {trace_file}")
            
            simulator = CacheSimulator.create_split(
                i_sets, i_bsize, i_assoc,
                d_sets, d_bsize, d_assoc
            )
        
        print(f"\nIniciando simulação...")
        simulator.process_trace(trace_file)
        simulator.print_statistics()
        
    except ValueError as e:
        print(f"\nErro: {e}")
        print_usage()
        sys.exit(1)
    except KeyboardInterrupt:
        print("\n\nSimulação interrompida pelo usuário.")
        sys.exit(0)

if __name__ == "__main__":
    main()