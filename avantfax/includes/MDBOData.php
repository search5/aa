# avantfax/includes/MDBOData.py
import pymysql  # 또는 sqlite3, mysql-connector-python
from typing import Optional, Dict, Any

class MDBObject:
    def __init__(self, db_config: Dict[str, str]):
        self.db_config = db_config
        self.connection = None
        self.cursor = None
        self.debug_mode = False

    def connect(self) -> bool:
        try:
            self.connection = pymysql.connect(
                host=self.db_config.get('host'),
                user=self.db_config.get('user'),
                password=self.db_config.get('password'),
                database=self.db_config.get('database')
            )
            self.cursor = self.connection.cursor()
            return True
        except Exception as e:
            if self.debug_mode:
                print(f"Connection Error: {e}")
            return False

    def insert(self, data: Dict[str, Any]) -> bool:
        columns = ', '.join(data.keys())
        placeholders = ', '.join(['%s'] * len(data))
        query = f"INSERT INTO {data.get('table', '')} ({columns}) VALUES ({placeholders})"

        try:
            self.cursor.execute(query, tuple(data.values()))
            self.connection.commit()
            return True
        except Exception as e:
            if self.debug_mode:
                print(f"Insert Error: {e}")
            self.connection.rollback()
            return False

    def update(self, data: Dict[str, Any], where_clause: str = '') -> bool:
        set_parts = ', '.join([f"{k} = %s" for k in data.keys()])
        query = f"UPDATE {data.get('table', '')} SET {set_parts} WHERE {where_clause}"

        try:
            self.cursor.execute(query, tuple(data.values()))
            self.connection.commit()
            return True
        except Exception as e:
            if self.debug_mode:
                print(f"Update Error: {e}")
            self.connection.rollback()
            return False

    def delete(self, where_clause: str = '') -> bool:
        query = f"DELETE FROM {self.db_config.get('table', '')} WHERE {where_clause}"
        try:
            self.cursor.execute(query)
            self.connection.commit()
            return True
        except Exception as e:
            if self.debug_mode:
                print(f"Delete Error: {e}")
            self.connection.rollback()
            return False

    def find(self, where_clause: str = '', limit: Optional[int] = None) -> list[Dict[str, Any]]:
        query = f"SELECT * FROM {self.db_config.get('table', '')} WHERE {where_clause}"
        if limit:
            query += f" LIMIT {limit}"

        try:
            self.cursor.execute(query)
            return [dict(zip([col[0] for col in self.cursor.description], row)) for row in self.cursor.fetchall()]
        except Exception as e:
            if self.debug_mode:
                print(f"Find Error: {e}")
            return []

    def get(self, where_clause: str = '') -> Optional[Dict[str, Any]]:
        query = f"SELECT * FROM {self.db_config.get('table', '')} WHERE {where_clause}"
        try:
            self.cursor.execute(query)
            row = self.cursor.fetchone()
            return dict(zip([col[0] for col in self.cursor.description], row)) if row else None
        except Exception as e:
            if self.debug_mode:
                print(f"Get Error: {e}")
            return None

    def close(self):
        if self.connection:
            self.connection.close()

# 예시 사용법
if __name__ == "__main__":
    db_config = {
        'host': 'localhost',
        'user': 'root',
        'password': '1234',
        'database': 'test_db'
    }
    mdb = MDBObject(db_config)
    if mdb.connect():
        print("Connected!")
        # 데이터 삽입 예시
        data = {'name': 'John', 'age': 30}
        mdb.insert(data)
