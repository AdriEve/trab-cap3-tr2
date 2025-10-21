import socket
import utils
import sys

def run_server(port, loss_rate, corruption_rate, output_file):
    HOST = '127.0.0.1' # Loopback
    
    # socket.SOCK_DGRAM para UDP
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((HOST, port))
        print(f"Servidor RDT 3.0 escutando em {HOST}:{port}")
        
        expected_seq_num = 0
        
        with open(output_file, 'wb') as f:
            while True:
                try:
                    # Espera por um pacote
                    packet, addr = sock.recvfrom(8192) # Buffer de 2KB

                    # 1. Verifica corrupção
                    if not utils.verify_checksum(packet):
                        print("Pacote corrompido recebido. Descartando.")
                        # (Requisito 2: não envia ACK)
                        continue

                    # 2. Desempacota
                    seq_num, data = utils.unpack_packet(packet)
                    
                    # 3. Verifica número de sequência
                    if seq_num == expected_seq_num:
                        print(f"Pacote {seq_num} recebido. Entregando dados.")
                        # Entrega os dados (escreve no arquivo)
                        f.write(data)
                        
                        # Prepara o ACK
                        ack_packet = utils.create_packet(seq_num, b'') # ACK é um pacote sem dados
                        
                        # Simula corrupção no ACK
                        ack_packet = utils.simulate_corruption(ack_packet, corruption_rate)

                        # Simula perda no ACK
                        if not utils.simulate_loss(loss_rate):
                            sock.sendto(ack_packet, addr)
                            print(f"ACK {seq_num} enviado.")
                        else:
                            print(f"ACK {seq_num} perdido (simulado).")
                        
                        # Muda para o próximo estado
                        expected_seq_num = 1 - expected_seq_num
                        
                    else: 
                        print(f"Pacote duplicado {seq_num} recebido. Reenviando ACK {seq_num}.")
                        ack_packet = utils.create_packet(seq_num, b'')
                        sock.sendto(ack_packet, addr)

                except KeyboardInterrupt:
                    print("\nServidor encerrado.")
                    break
                except Exception as e:
                    print(f"Erro no servidor: {e}")
                    

if __name__ == "__main__":
    PORT = int(sys.argv[1])
    LOSS = float(sys.argv[2])
    CORRUPT = float(sys.argv[3])
    FILE = sys.argv[4]
    run_server(PORT, LOSS, CORRUPT, FILE)