from socket import *
from packet import Packet


def main():
    client_socket = socket(AF_INET, SOCK_DGRAM)
    selected_movie_url = select_movie(client_socket)
    manifest = fetch_manifest(client_socket, selected_movie_url)
    client_socket.close()


def select_movie(client_socket):
    index = input('영화의 인덱스를 입력해주세요: ')
    request_packet = Packet.make('GET_INDEX', movie_id=index)
    client_socket.sendto(request_packet, ('127.0.0.1', 60001))
    web_response, web_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(web_response)
    print(response_message)
    if response_message['type'] == 'RESPONSE_INDEX':
        print(f'선택된 영화의 주소를 불러왔습니다. {response_message['index_url']}')
        return response_message['index_url']
    else:
        print('예상치 못한 패킷이 왔습니다.')
        return None


def fetch_manifest(client_socket, selected_url):
    print('LDNS를 통해 Manifest 파일을 불러옵니다.')
    request_packet = Packet.make('QUERY', index_url=selected_url)
    client_socket.sendto(request_packet, ('127.0.0.1', 60000))
    ldns_response, ldns_address = client_socket.recvfrom(1024)
    response_message = Packet.parse(ldns_response)
    print(response_message)
    if response_message['type'] == 'MANIFEST':
        # TODO: Mainfest 구현
        print(f'Manifest 파일을 불러왔습니다.')
        return None
    else:
        print('예상치 못한 패킷이 왔습니다.')
        return None


if __name__ == '__main__':
    main()
