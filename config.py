"""
Constantes do hardware simulado definido no enunciado do Trabalho GB.
    - Memória principal (física): 64 KB
    - Memória virtual:            1 MB
    - Página / frame:             8 KB
"""

# --- Tamanhos brutos (em bytes), exatamente como no enunciado --------------
KB = 1024
MB = 1024 * 1024

MEM_VIRTUAL = 1 * MB        # 1 MB  -> espaço de endereçamento virtual
MEM_FISICA  = 64 * KB       # 64 KB -> memória principal
PAGE_SIZE   = 8 * KB        # 8 KB  -> tamanho de cada página e de cada frame

# --- Valores derivados ------------------------------------------------------
N_PAGES  = MEM_VIRTUAL // PAGE_SIZE   # 1 MB  / 8 KB = 128 páginas virtuais
N_FRAMES = MEM_FISICA  // PAGE_SIZE   # 64 KB / 8 KB = 8 frames físicos

# --- Layout do endereço -----------------------------------------------------
# Endereço virtual  = 20 bits (2^20 = 1 MB)
# Offset            = 13 bits (2^13 = 8 KB)
# Nº da página      = 20 - 13 = 7 bits  -> 128 páginas
# Nº do frame       = 16 - 13 = 3 bits  -> 8 frames
OFFSET_BITS = (PAGE_SIZE - 1).bit_length()
OFFSET_MASK = PAGE_SIZE - 1
VADDR_BITS  = (MEM_VIRTUAL - 1).bit_length()
PADDR_BITS  = (MEM_FISICA - 1).bit_length()
