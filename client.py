from socket import *

from packet import Packet


def main():
    clientSocket = socket(AF_INET, SOCK_DGRAM)
    selectedMovie = selectMovie(clientSocket)

    clientSocket.close()


def selectMovie(clientSocket):
    index = input('Input index: ')
    request = Packet.make('GET_INDEX', data=index)
    clientSocket.sendto(request.encode(), ('127.0.0.1', 60001))
    webResponse, serverAddress = clientSocket.recvfrom(1024)
    responseMessage = Packet.parse(webResponse)
    print(responseMessage)
    if responseMessage['type'] == 'RESPONSE_INDEX':
        return responseMessage['data']


if __name__ == '__main__':
    main()
