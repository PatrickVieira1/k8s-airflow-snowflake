import pytest

from snowflake_loader.config import SnowflakeConfig


def test_from_env(monkeypatch):
    monkeypatch.setenv('SNOWFLAKE_USER', 'patrick')
    monkeypatch.setenv('SNOWFLAKE_PASSWORD', 'secret')
    monkeypatch.setenv('SNOWFLAKE_ACCOUNT', 'xy12345')
    monkeypatch.setenv('SNOWFLAKE_DATABASE', 'ANALYTICS')
    monkeypatch.setenv('SNOWFLAKE_SCHEMA', 'PUBLIC')
    config = SnowflakeConfig.from_env()
    assert config.user == 'patrick'
    assert config.warehouse == 'COMPUTE_WH'


def test_missing_env_raises(monkeypatch):
    monkeypatch.delenv('SNOWFLAKE_USER', raising=False)
    with pytest.raises(KeyError):
        SnowflakeConfig.from_env()
