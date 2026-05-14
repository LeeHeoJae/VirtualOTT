from socket import *
import json


def main():
    clientSocket = socket(AF_INET, SOCK_DGRAM)
    selectedMovie = selectMovie(clientSocket)

    clientSocket.close()


def selectMovie(clientSocket):
    index = input('Input index: ')
    message = json.dumps({'type': 'GET_INDEX', 'data': index})
    clientSocket.sendto(message.encode(), ('127.0.0.1', 60001))
    response, serverAddress = clientSocket.recvfrom(1024)
    responseMessage = json.loads(response.decode())
    print(responseMessage)
    if responseMessage['type'] == 'RESPONSE_INDEX':
        return responseMessage['data']

if __name__ == '__main__':
    main()