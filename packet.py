import json


class Packet:
    @staticmethod
    def make(type, **kwargs):
        data = {
            'type': type,
            **kwargs
        }
        return json.dumps(data).encode()
    @staticmethod
    def parse(data):
        return json.loads(data.decode())