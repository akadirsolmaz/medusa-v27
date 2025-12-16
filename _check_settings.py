from src.config.settings import get_settings
s = get_settings()
print("ENV=", s.ENV)
print("HOT=", s.hot_db_name)
print("COLD=", s.cold_db_name)
print("CONN_HOT=", s.connection_string_hot)
