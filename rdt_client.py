import socket
import utils
import time
import sys

def run_client(server_host, server_port, loss_rate, corruption_rate, input_file):
    SERVER_ADDR = (server_host, server_port)
    CHUNK_SIZE = 4096 # Tamanho dos dados por pacote

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        
        current_seq_num = 0
        rtt_calc = utils.RTTCalculator()
        
        # Logs
        total_bytes_sent = 0
        retransmissions = 0
        start_time = time.time()
        
        with open(input_file, 'rb') as f:
            while True:
                data = f.read(CHUNK_SIZE)
                if not data:
                    packet = utils.create_packet(current_seq_num, b'') 
                else:
                    packet = utils.create_packet(current_seq_num, data)

                ack_received = False
                is_retransmission = False
                
                while not ack_received:
                    packet_to_send = utils.simulate_corruption(packet, corruption_rate)
                    
                    if not utils.simulate_loss(loss_rate):
                        sock.sendto(packet_to_send, SERVER_ADDR)
                        send_time = time.time()
                        if not is_retransmission:
                            print(f"Enviando pacote {current_seq_num}...")
                        else:
                            retransmissions += 1
                            print(f"RETRANSMITINDO pacote {current_seq_num}...")
                    else:
                        print(f"Pacote {current_seq_num} perdido (simulado).")
                        send_time = time.time()

                    timeout = rtt_calc.timeout_interval
                    sock.settimeout(timeout)
                    print(f"Aguardando ACK {current_seq_num}. (Timeout: {timeout:.3f}s)")
                    
                    try:
                        ack_packet, _ = sock.recvfrom(utils.HEADER_SIZE)
                        recv_time = time.time()

                        if not utils.verify_checksum(ack_packet):
                            print("ACK corrompido recebido. Aguardando timeout...")
                            continue 
                        
                        ack_num, _ = utils.unpack_packet(ack_packet)
                        
                        if ack_num == current_seq_num:
                            print(f"ACK {ack_num} recebido.")
                            
                            if not is_retransmission:
                                sample_rtt = recv_time - send_time
                                rtt_calc.update_rtt(sample_rtt)
                                print(f"  > Novo EstimatedRTT: {rtt_calc.estimated_rtt:.3f}s")
                                print(f"  > Novo Timeout: {rtt_calc.timeout_interval:.3f}s")

                            ack_received = True
                            
                        else:
                            print(f"ACK duplicado {ack_num} recebido. Ignorando.")
                    
                    except socket.timeout:
                        print(f"TIMEOUT! Estouro esperando por ACK {current_seq_num}.")
                        is_retransmission = True

                
                if not data:
                    print("Envio do arquivo concluído.")
                    break

                total_bytes_sent += len(data)
                current_seq_num = 1 - current_seq_num
        
        end_time = time.time()
        total_time = end_time - start_time
        vazao = (total_bytes_sent * 8) / total_time / 1_000_000 
        
        print("\n--- Estatísticas Finais ---")
        print(f"Tempo total: {total_time:.2f} s")
        print(f"Total de dados enviados: {total_bytes_sent / 1024:.2f} KB")
        print(f"Total de retransmissões: {retransmissions}")
        print(f"Vazão (Throughput) do RDT 3.0: {vazao:.4f} Mbps")

if __name__ == "__main__":
    HOST = sys.argv[1]
    PORT = int(sys.argv[2])
    LOSS = float(sys.argv[3])
    CORRUPT = float(sys.argv[4])
    FILE = sys.argv[5]
    run_client(HOST, PORT, LOSS, CORRUPT, FILE)