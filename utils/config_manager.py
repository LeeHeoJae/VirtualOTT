class ConfigManager:
    def __new__(cls):
        if not hasattr(cls, 'instance'):
            cls.instance = super(ConfigManager, cls).__new__(cls)
        return cls.instance

    def __init__(self):
        self._data = {}
        self.parse_data()

    def parse_data(self):
        from pathlib import Path
        current_path = Path(__file__).resolve()
        utils_dir = current_path.parent
        fp = open(utils_dir / 'config.txt')
        for line in fp.readlines():
            if not '=' in line:
                continue
            line = line.strip()
            name, value = line.split('=')
            name = name.strip()
            value = value.strip()
            (ip, port) = value.split(':')
            self._data[name] = (ip.strip(), int(port.strip()))
        fp.close()

    def get_address(self, name):
        return self._data[name]
