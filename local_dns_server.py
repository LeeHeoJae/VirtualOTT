from socket import *
from packet import Packet

# 목표: client 에게 query를 받으면 dns 서버들에게 query를 보내서 최종적으로 manifest 파일을 client에게 보내는 것

def main():
    server_port = 60000
    server_socket = socket(AF_INET, SOCK_DGRAM)
    server_socket.bind(('', server_port))
    print('local dns server 시작')
    while True:
        request, client_address = server_socket.recvfrom(2048)
        json_message = Packet.parse(request)



def ask2DNS(serverSocket):
def ask_dns(server_socket, target_dns, query_value):

if __name__ == '__main__':
    main()