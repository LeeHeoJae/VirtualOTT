from socket import *
from packet import Packet

# 목표: client 에게 query를 받으면 dns 서버들에게 query를 보내서 최종적으로 manifest 파일을 client에게 보내는 것

def main():
    serverPort = 60000
    serverSocket = socket(AF_INET, SOCK_DGRAM)
    serverSocket.bind(('', serverPort))
    print('local dns server 시작')
    while True:
        response, clientAddress = serverSocket.recvfrom(2048)
        jsonMessage = json.loads(response.decode())



def ask2DNS(serverSocket):

if __name__ == '__main__':
    main()