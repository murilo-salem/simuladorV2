#!/usr/bin/env python3
import struct
import random

def generate_trace_file(filename, num_accesses=10000):
    """
    Gera um arquivo de trace binário para testar o simulador de cache.
    
    Formato de cada entrada:
    - 1 byte: tipo de acesso (0=read data, 1=write data, 2=instruction fetch)
    - 4 bytes: endereço (32 bits, unsigned int)
    """
    
    with open(filename, 'wb') as f:
        print(f"Gerando arquivo de trace: {filename}")
        print(f"Número de acessos: {num_accesses}\n")
        
        # Padrões de acesso para simular comportamento realista
        
        # 1. Acesso sequencial (simulando loop ou array)
        print("1. Gerando acessos sequenciais...")
        base_addr = 0x00001000
        for i in range(1000):
            # Instrução
            f.write(struct.pack('B', 2))  # instruction fetch
            f.write(struct.pack('I', base_addr + i * 4))
            
            # Acesso a dados
            f.write(struct.pack('B', 0))  # read data
            f.write(struct.pack('I', 0x00010000 + i * 4))
        
        # 2. Acessos com localidade temporal (mesmo endereço múltiplas vezes)
        print("2. Gerando acessos com localidade temporal...")
        hot_addresses = [0x00002000, 0x00002010, 0x00002020, 0x00002030]
        for _ in range(500):
            addr = random.choice(hot_addresses)
            access_type = random.choice([0, 1, 2])
            f.write(struct.pack('B', access_type))
            f.write(struct.pack('I', addr))
        
        # 3. Acessos com stride (simulando matriz)
        print("3. Gerando acessos com stride...")
        base_addr = 0x00020000
        stride = 64  # stride de 64 bytes
        for i in range(500):
            f.write(struct.pack('B', 0))  # read data
            f.write(struct.pack('I', base_addr + (i % 100) * stride))
        
        # 4. Acessos totalmente aleatórios (pior caso)
        print("4. Gerando acessos aleatórios...")
        for _ in range(1000):
            access_type = random.randint(0, 2)
            # Endereços aleatórios no espaço de 32 bits (limitado para ser realista)
            address = random.randint(0x00001000, 0x00100000)
            f.write(struct.pack('B', access_type))
            f.write(struct.pack('I', address))
        
        # 5. Simulação de chamadas de função (push/pop de pilha)
        print("5. Gerando acessos de pilha...")
        stack_base = 0x7FFFF000
        stack_ptr = stack_base
        for i in range(200):
            # Instruction fetch (chamada de função)
            f.write(struct.pack('B', 2))
            f.write(struct.pack('I', 0x00005000 + i * 4))
            
            # Push na pilha
            stack_ptr -= 4
            f.write(struct.pack('B', 1))  # write
            f.write(struct.pack('I', stack_ptr))
            
            # Acesso a variável local
            f.write(struct.pack('B', 0))  # read
            f.write(struct.pack('I', stack_ptr - 8))
        
        # 6. Mistura de padrões para simular programa real
        print("6. Gerando padrões mistos...")
        remaining = num_accesses - 2000 - 500 - 500 - 1000 - 600
        if remaining > 0:
            for _ in range(remaining):
                pattern = random.randint(0, 3)
                
                if pattern == 0:  # Sequencial
                    base = random.randint(0x00001000, 0x00050000)
                    offset = random.randint(0, 100) * 4
                    address = base + offset
                elif pattern == 1:  # Localidade temporal
                    address = random.choice(hot_addresses)
                elif pattern == 2:  # Stride
                    base = 0x00020000
                    address = base + random.randint(0, 50) * 64
                else:  # Aleatório
                    address = random.randint(0x00001000, 0x00100000)
                
                access_type = random.randint(0, 2)
                f.write(struct.pack('B', access_type))
                f.write(struct.pack('I', address))
    
    print(f"\n✓ Arquivo '{filename}' gerado com sucesso!")
    print(f"  Tamanho: {num_accesses * 5} bytes ({num_accesses} acessos)")
    return filename

def generate_simple_trace(filename, num_accesses=100):
    """
    Gera um arquivo de trace simples e pequeno para testes iniciais.
    """
    with open(filename, 'wb') as f:
        print(f"Gerando arquivo de trace simples: {filename}")
        
        # Padrão muito simples: acesso sequencial
        for i in range(num_accesses):
            # Alterna entre instrução e dado
            if i % 2 == 0:
                access_type = 2  # instruction
                address = 0x00001000 + i * 4
            else:
                access_type = 0  # read data
                address = 0x00010000 + i * 4
            
            f.write(struct.pack('B', access_type))
            f.write(struct.pack('I', address))
    
    print(f"✓ Arquivo '{filename}' gerado com sucesso!")
    print(f"  Tamanho: {num_accesses * 5} bytes ({num_accesses} acessos)")

def generate_conflict_test(filename):
    """
    Gera um trace específico para testar misses de conflito.
    Acessa endereços que mapeiam para o mesmo conjunto.
    """
    with open(filename, 'wb') as f:
        print(f"Gerando arquivo de teste de conflito: {filename}")
        
        # Para cache com 256 conjuntos, bloco de 4 bytes
        # Endereços que mapeiam para o mesmo conjunto (conjunto 0)
        # assumindo offset=2 bits, index=8 bits
        
        # Endereços: 0x0000, 0x0400, 0x0800, 0x0C00, etc.
        # Todos mapeiam para conjunto 0 (considerando 256 conjuntos)
        
        num_conflicts = 10
        for iteration in range(5):
            for i in range(num_conflicts):
                address = i * 1024  # 0x400 = 1024
                f.write(struct.pack('B', 0))  # read
                f.write(struct.pack('I', address))
    
    print(f"✓ Arquivo '{filename}' gerado com sucesso!")

def print_trace_info(filename, num_entries=10):
    """
    Lê e exibe as primeiras entradas do arquivo de trace.
    """
    print(f"\nLendo primeiras {num_entries} entradas de '{filename}':")
    print("-" * 60)
    
    access_types = {0: "READ_DATA", 1: "WRITE_DATA", 2: "INSTRUCTION"}
    
    try:
        with open(filename, 'rb') as f:
            for i in range(num_entries):
                access_byte = f.read(1)
                if not access_byte:
                    break
                    
                access_type = struct.unpack('B', access_byte)[0]
                address_bytes = f.read(4)
                
                if len(address_bytes) < 4:
                    break
                
                address = struct.unpack('I', address_bytes)[0]
                
                print(f"{i+1:3d}. {access_types.get(access_type, 'UNKNOWN'):12s} @ 0x{address:08X}")
        
        print("-" * 60)
    except FileNotFoundError:
        print(f"Erro: Arquivo '{filename}' não encontrado.")

if __name__ == "__main__":
    import sys
    
    print("=" * 60)
    print("GERADOR DE ARQUIVOS DE TRACE PARA SIMULADOR DE CACHE")
    print("=" * 60)
    print()
    
    # Gera diferentes arquivos de teste
    print("Escolha o tipo de trace a gerar:")
    print("1. Trace completo (10.000 acessos) - Recomendado")
    print("2. Trace simples (100 acessos) - Para teste rápido")
    print("3. Trace de conflito - Para testar misses de conflito")
    print("4. Todos os traces acima")
    print()
    
    if len(sys.argv) > 1:
        choice = sys.argv[1]
    else:
        choice = input("Digite sua escolha (1-4) [1]: ").strip() or "1"
    
    print()
    
    if choice == "1":
        filename = generate_trace_file("trace.bin", 10000)
        print_trace_info(filename)
    elif choice == "2":
        generate_simple_trace("trace_simple.bin", 100)
        print_trace_info("trace_simple.bin")
    elif choice == "3":
        generate_conflict_test("trace_conflict.bin")
        print_trace_info("trace_conflict.bin")
    elif choice == "4":
        generate_trace_file("trace.bin", 10000)
        generate_simple_trace("trace_simple.bin", 100)
        generate_conflict_test("trace_conflict.bin")
        print("\n✓ Todos os arquivos gerados!")
    else:
        print("Opção inválida. Gerando trace completo por padrão...")
        filename = generate_trace_file("trace.bin", 10000)
        print_trace_info(filename)
    
    print("\n" + "=" * 60)
    print("EXEMPLOS DE USO DO SIMULADOR:")
    print("=" * 60)
    print("\n# Cache unificada (configuração padrão):")
    print("python cache_simulator.py 1024 4 1 trace.bin")
    print("\n# Cache 4-way associativa:")
    print("python cache_simulator.py 256 8 4 trace.bin")
    print("\n# Cache split (separada para instruções e dados):")
    print("python cache_simulator.py 512 16 2 1 trace.bin")
    print("\n# Teste rápido com trace simples:")
    print("python cache_simulator.py 64 4 1 trace_simple.bin")
    print("=" * 60)