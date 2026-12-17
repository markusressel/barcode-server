import copy

from container_app_conf.util import config_entries_to_dict

from barcode_server.config import AppConfig
from tests import TestBase


class ConfigTest(TestBase):

    @staticmethod
    def _parse(entry, value):
        # work on a copy, AppConfig is a singleton shared by all tests
        entry = copy.deepcopy(entry)
        entry.value = value
        return entry.value

    def _assert_valid(self, entry, *values):
        for value in values:
            with self.subTest(value=value):
                self._parse(entry, value)

    def _assert_invalid(self, entry, *values):
        for value in values:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    self._parse(entry, value)

    def test_log_level(self):
        self._assert_valid(AppConfig.LOG_LEVEL,
                           "CRITICAL", "FATAL", "ERROR", "WARN", "WARNING", "INFO", "DEBUG", "NOTSET", "debug")
        self._assert_invalid(AppConfig.LOG_LEVEL, "INFOX", " CRITICAL", "IN", "INFO DEBUG")

    def test_id(self):
        self._assert_valid(AppConfig.INSTANCE_ID, "kitchen", "cash-register_1.a+b/c#d")
        self._assert_invalid(AppConfig.INSTANCE_ID, "abc def!", "abc ", "")

    def test_http_method(self):
        self._assert_valid(AppConfig.HTTP_METHOD, "GET", "POST", "PUT", "PATCH")
        self._assert_invalid(AppConfig.HTTP_METHOD, "GETX", "POSTGET", "DELETE", "post")

    def test_ports(self):
        for entry in (AppConfig.SERVER_PORT, AppConfig.MQTT_PORT):
            self._assert_valid(entry, 1, 65535)
            self._assert_invalid(entry, 0, 65536)

    def test_mqtt_qos(self):
        self._assert_valid(AppConfig.MQTT_QOS, 0, 1, 2)
        self._assert_invalid(AppConfig.MQTT_QOS, -1, 3)

    def test_http_headers(self):
        self.assertEqual(
            ["Content-Type: application/json", "X-Empty:"],
            self._parse(AppConfig.HTTP_HEADERS, ["Content-Type: application/json", "X-Empty:"]))
        self._assert_invalid(AppConfig.HTTP_HEADERS, ["NoColonHeader"], [": value"], "A: b,NoColon")

    def test_http_headers_are_redacted(self):
        entry = copy.deepcopy(AppConfig.HTTP_HEADERS)
        entry.value = ["Authorization: Bearer s3cr3t"]
        printed = config_entries_to_dict([entry], hide_secrets=True)
        self.assertEqual("_REDACTED_", printed["barcode_server"]["http"]["headers"])
