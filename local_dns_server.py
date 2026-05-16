from socket import *
from packet import Packet

# 목표: client 에게 query를 받으면 dns 서버들에게 query를 보내서 최종적으로 manifest 파일을 client에게 보내는 것

def main():
    server_port = 60000
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('Local DNS Server 시작')
    while True:
        request, client_address = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        # query, response, manifest 세 가지 중 하나
        if json_message['type'] == 'QUERY':
            print('Client에게서 Query')
            ask_dns(server_socket, 'NET', json_message['index_url'])
        elif json_message['type'] == 'RESPONSE':
            print('Net+ DNS 서버에게서 Response')
            ask_dns(server_socket, 'CDN', json_message['index_url'])
        elif json_message['type'] == 'MANIFEST':
            print('abCDN DNS 서버에게서 MANIFEST를 Response')
            send_response_client(server_socket, json_message)


def ask_dns(server_socket, target_dns, query_value):
    # TODO: config.txt에서 target_dns에 해당하는 아이피와 포트 불러오기
    if target_dns == 'NET':
        dns_ip = '127.0.0.1'
        dns_port = '60002'
    else:  # CDN
        dns_ip = '127.0.0.1'
        dns_port = '60003'
    request_packet = Packet.make('QUERY', index_url=query_value)
    server_socket.sendto(request_packet, (dns_ip, dns_port))

if __name__ == '__main__':
    main()