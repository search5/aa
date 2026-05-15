from unittest.mock import patch
from avantfax.config_validation import validate_config


class TestValidateConfig:
    @patch.dict("os.environ", {"SECRET_KEY": "a" * 32}, clear=True)
    def test_valid_config(self):
        warnings = validate_config()
        assert len(warnings) == 0

    @patch.dict("os.environ", {}, clear=True)
    def test_missing_secret_key(self):
        warnings = validate_config()
        assert any("SECRET_KEY" in w for w in warnings)

    @patch.dict("os.environ", {"SECRET_KEY": "short"}, clear=True)
    def test_short_secret_key(self):
        warnings = validate_config()
        assert any("too short" in w for w in warnings)
