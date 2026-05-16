from socket import *

from packet import Packet


def main():
    client_socket = socket(AF_INET, SOCK_DGRAM)
    selected_movie = select_movie(client_socket)

    client_socket.close()


def select_movie(client_socket):
    index = input('Input index: ')
    request = Packet.make('GET_INDEX', data=index)
    client_socket.sendto(request.encode(), ('127.0.0.1', 60001))
    web_response, server_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(web_response)
    print(response_message)
    if response_message['type'] == 'RESPONSE_INDEX':
        return response_message['data']


if __name__ == '__main__':
    main()
