import pytest

from src.config import ConfigurationError, Settings


def test_telegram_enabled_requires_credentials(tmp_path) -> None:
    settings = Settings(
        root_dir=tmp_path,
        data_dir=tmp_path / "data",
        artifacts_dir=tmp_path / "artifacts",
        tmp_dir=tmp_path / "tmp",
        telegram_enabled=True,
        telegram_bot_token="",
        telegram_chat_id="",
    )

    with pytest.raises(ConfigurationError, match="TELEGRAM_BOT_TOKEN"):
        settings.validate()


def test_valid_telegram_config_passes(tmp_path) -> None:
    settings = Settings(
        root_dir=tmp_path,
        data_dir=tmp_path / "data",
        artifacts_dir=tmp_path / "artifacts",
        tmp_dir=tmp_path / "tmp",
        telegram_enabled=True,
        telegram_bot_token="placeholder-token",
        telegram_chat_id="placeholder-chat-id",
    )

    settings.validate()
