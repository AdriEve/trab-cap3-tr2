import struct
import random
import time

HEADER_FORMAT = '!BH'
HEADER_SIZE = struct.calcsize(HEADER_FORMAT)

def calculate_checksum(data: bytes) -> int:
    """
    Calcula o checksum de 16 bits (soma de complemento de 1) 
    como no UDP/TCP.
    """
    s = 0
    for i in range(0, len(data), 2):
        if i + 1 < len(data):
            w = data[i] + (data[i+1] << 8)
        else:
            w = data[i]
        s = s + w
    
    s = (s >> 16) + (s & 0xffff)
    s = s + (s >> 16)
    
    result = ~s & 0xffff
    return result

def create_packet(seq_num: int, data: bytes = b'') -> bytes:
    """
    Cria um pacote (dados ou ACK) com checksum.
    O checksum é calculado sobre o (seq_num + data).
    """
    header_sem_checksum = struct.pack(HEADER_FORMAT, seq_num, 0)
    pacote_sem_checksum = header_sem_checksum + data
    
    checksum = calculate_checksum(pacote_sem_checksum)
    
    header_final = struct.pack(HEADER_FORMAT, seq_num, checksum)
    return header_final + data

def verify_checksum(packet: bytes) -> bool:
    """Verifica se o checksum do pacote é válido."""
    try:
        return calculate_checksum(packet) == 0
    except Exception:
        return False

def unpack_packet(packet: bytes) -> (int, bytes):
    """Desempacota o pacote, assumindo que o checksum já foi verificado."""
    header = packet[:HEADER_SIZE]
    data = packet[HEADER_SIZE:]
    seq_num, _ = struct.unpack(HEADER_FORMAT, header)
    return seq_num, data


def simulate_loss(loss_rate: float) -> bool:
    """Retorna True se o pacote deve ser perdido, False caso contrário."""
    return random.random() < loss_rate

def simulate_corruption(packet: bytes, corruption_rate: float) -> bytes:
    """
    Simula um 'bit flip' simples no pacote se a taxa de corrupção for atingida.
    """
    if random.random() < corruption_rate:
        index = random.randint(0, len(packet) - 1)
        bit_flip = 1 << random.randint(0, 7)
        
        packet_list = bytearray(packet)
        packet_list[index] ^= bit_flip
        return bytes(packet_list)
    return packet

class RTTCalculator:
    def __init__(self, alpha=0.125, beta=0.25, initial_rtt=1.0, initial_dev=0.5):
        self.alpha = alpha
        self.beta = beta
        self.estimated_rtt = initial_rtt
        self.dev_rtt = initial_dev
        self.timeout_interval = self.estimated_rtt + 4 * self.dev_rtt

    def update_rtt(self, sample_rtt: float):
        """Atualiza o RTT e o Timeout usando EWMA."""
        self.estimated_rtt = (1 - self.alpha) * self.estimated_rtt + self.alpha * sample_rtt
        
        sample_dev = abs(sample_rtt - self.estimated_rtt)
        self.dev_rtt = (1 - self.beta) * self.dev_rtt + self.beta * sample_dev
        
        self.timeout_interval = self.estimated_rtt + 4 * self.dev_rtt
        
        self.timeout_interval = max(0.1, self.timeout_interval)