import json


class Packet:
    # LDNS에서 어떤 클라이언트가 보낸 패킷이었는지 기억하기 위한 변수
    transaction_id = 0

    @classmethod
    def make(cls, packet_type, transaction_id=None, **kwargs):
        if transaction_id is None:
            current_id = cls.transaction_id
            cls.transaction_id += 1
        else:
            current_id = transaction_id
        data = {
            'type': packet_type,
            'transaction_id': current_id,
            **kwargs
        }
        return json.dumps(data).encode()

    @staticmethod
    def parse(data):
        return json.loads(data.decode())
