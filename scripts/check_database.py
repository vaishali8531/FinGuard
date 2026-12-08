import json
from src.database import check_connection

if __name__ == "__main__":
    print(json.dumps(check_connection(), indent=2))
