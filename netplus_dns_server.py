from socket import *
from packet import Packet

# 목표: query를 받으면 abCDN DNS 서버 주소를 response
# request: {
#     'type' : 'QUERY',
#     'data' : 'abCDN.net'
# }
# response: {
#     'type': 'RESPONSE',
#     'ip' : '127.0.0.1'
#     'port' : '60003'
# }


def main():
    server_port = 60002
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('Net+ dns server 시작')
    while True:
        request, (ldns_address, ldns_port) = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)
        # query 단 하나
        if json_message['type'] == 'QUERY':
            print('LDNS에게 response')
            send_response_ldns(server_socket, json_message['data'], ldns_port)



def send_response_ldns(server_socket, address, ldns_port):
    # TODO: config.txt에서 address에 해당하는 아이피와 포트 불러오기
    data = {
        'ip': '127.0.0.1',
        'port': '60003'
    }
    server_socket.sendto(Packet.make('RESPONSE', **data), ('127.0.0.1', ldns_port))

if __name__ == '__main__':
    main()
