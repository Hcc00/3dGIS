from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    PROJECT_NAME: str = "3D-UHI Wuhan"
    API_V1_PREFIX: str = "/api/v1"
    EXTERNAL_DATA_DIR: str = r"C:\Users\hcc\Desktop\上机作业\影像数据"
    BACKEND_DATA_DIR: str = "data"


settings = Settings()
