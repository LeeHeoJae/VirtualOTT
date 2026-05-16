from socket import *
from packet import Packet


def main():
    client_socket = socket(AF_INET, SOCK_DGRAM)
    selected_movie_url = select_movie(client_socket)
    print(f'선택된 영화의 주소를 불러왔습니다. {selected_movie_url}')

    client_socket.close()


def select_movie(client_socket):
    index = input('Input index: ')
    request_packet = Packet.make('GET_INDEX', movie_id=index)
    client_socket.sendto(request_packet, ('127.0.0.1', 60001))
    web_response, server_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(web_response)
    print(response_message)
    if response_message['type'] == 'RESPONSE_INDEX':
        return response_message['index_url']

if __name__ == '__main__':
    main()
