from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Shelter Routing Demo API"
    app_env: str = "dev"
    database_url: str = "sqlite:///./demo.db"

    unacast_base_url: str = "https://api.unacast.com"
    unacast_api_key: str = ""
    unacast_locations_path: str = "/v1/locations"

    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_phone: str = ""
    sms_dry_run: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
