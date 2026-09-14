import os
import unittest
from unittest.mock import MagicMock, patch


class ReportS3RegionTest(unittest.TestCase):
    def setUp(self):
        self._region = os.environ.get("AWS_REGION")
        self._default = os.environ.get("AWS_DEFAULT_REGION")

    def tearDown(self):
        if self._region is None:
            os.environ.pop("AWS_REGION", None)
        else:
            os.environ["AWS_REGION"] = self._region
        if self._default is None:
            os.environ.pop("AWS_DEFAULT_REGION", None)
        else:
            os.environ["AWS_DEFAULT_REGION"] = self._default

    def _client_kwargs(self):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        with patch.object(s3_mod, "boto3") as boto:
            boto.client.return_value = MagicMock()
            s3_mod.create_s3_client()
            return boto.client.call_args.kwargs

    def test_unsubstituted_helm_token_uses_us_west_2(self):
        os.environ["AWS_REGION"] = "#{AWS_REGION}#"
        os.environ.pop("AWS_DEFAULT_REGION", None)
        self.assertEqual(self._client_kwargs()["region_name"], "us-west-2")

    def test_missing_env_uses_us_west_2(self):
        os.environ.pop("AWS_REGION", None)
        os.environ.pop("AWS_DEFAULT_REGION", None)
        self.assertEqual(self._client_kwargs()["region_name"], "us-west-2")

    def test_explicit_region_is_kept(self):
        os.environ["AWS_REGION"] = "us-west-2"
        self.assertEqual(self._client_kwargs()["region_name"], "us-west-2")


if __name__ == "__main__":
    unittest.main()
