import os
import unittest
from unittest.mock import MagicMock, patch
from botocore.exceptions import ClientError


class ParseS3UrlTest(unittest.TestCase):
    def test_virtual_host_us_east_1(self):
        from cpat_api.modules.reporte.utils.s3 import parse_s3_url

        bucket, key = parse_s3_url(
            "https://bucket-cpat-cert.s3.amazonaws.com/reports/Consolidado.xlsx?X-Amz-Algorithm=AWS4-HMAC-SHA256"
        )
        self.assertEqual(bucket, "bucket-cpat-cert")
        self.assertEqual(key, "reports/Consolidado.xlsx")

    def test_virtual_host_regional(self):
        from cpat_api.modules.reporte.utils.s3 import parse_s3_url

        bucket, key = parse_s3_url(
            "https://bucket-cpat-cert.s3.us-west-2.amazonaws.com/reports/a.xlsx"
        )
        self.assertEqual(bucket, "bucket-cpat-cert")
        self.assertEqual(key, "reports/a.xlsx")

    def test_path_style(self):
        from cpat_api.modules.reporte.utils.s3 import parse_s3_url

        bucket, key = parse_s3_url("https://s3.us-west-2.amazonaws.com/bucket-cpat-cert/reports/a.xlsx")
        self.assertEqual(bucket, "bucket-cpat-cert")
        self.assertEqual(key, "reports/a.xlsx")

    def test_not_s3(self):
        from cpat_api.modules.reporte.utils.s3 import parse_s3_url

        self.assertIsNone(parse_s3_url("https://cpat.cert.digital.gob.cl/reportes"))


class ReportS3RegionTest(unittest.TestCase):
    def setUp(self):
        self._region = os.environ.get("AWS_REGION")
        self._default = os.environ.get("AWS_DEFAULT_REGION")
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        s3_mod._BUCKET_REGION_CACHE.clear()

    def tearDown(self):
        if self._region is None:
            os.environ.pop("AWS_REGION", None)
        else:
            os.environ["AWS_REGION"] = self._region
        if self._default is None:
            os.environ.pop("AWS_DEFAULT_REGION", None)
        else:
            os.environ["AWS_DEFAULT_REGION"] = self._default

    def _patch_clients(self, header_region="us-west-2"):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        probe = MagicMock()
        probe.head_bucket.return_value = {
            "ResponseMetadata": {"HTTPHeaders": {"x-amz-bucket-region": header_region}}
        }
        signer = MagicMock()
        signer.generate_presigned_url.return_value = (
            f"https://bucket-cpat-cert.s3.{header_region}.amazonaws.com/reports/a.xlsx"
        )

        def factory(_service, **kwargs):
            if kwargs.get("region_name") == "us-east-1":
                return probe
            return signer

        return patch.object(s3_mod, "boto3") , factory, signer

    def test_bucket_header_wins_over_env_us_east_1(self):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        os.environ["AWS_REGION"] = "us-east-1"
        os.environ.pop("AWS_DEFAULT_REGION", None)
        boto_patch, factory, signer = self._patch_clients("us-west-2")
        with boto_patch as boto:
            boto.client.side_effect = factory
            url = s3_mod.generate_presigned_url(
                "get_object",
                {"Bucket": "bucket-cpat-cert", "Key": "reports/a.xlsx"},
                60,
            )
        self.assertIn("us-west-2", url)
        self.assertEqual(s3_mod.bucket_region("bucket-cpat-cert"), "us-west-2")
        signer.generate_presigned_url.assert_called_once()

    def test_head_redirect_header(self):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        os.environ["AWS_REGION"] = "us-east-1"
        probe = MagicMock()
        probe.head_bucket.side_effect = ClientError(
            {
                "Error": {"Code": "301", "Message": "Moved"},
                "ResponseMetadata": {"HTTPHeaders": {"x-amz-bucket-region": "us-west-2"}},
            },
            "HeadBucket",
        )
        with patch.object(s3_mod, "boto3") as boto:
            boto.client.return_value = probe
            self.assertEqual(s3_mod.bucket_region("bucket-cpat-cert"), "us-west-2")

    def test_unsubstituted_token_falls_back_when_probe_fails(self):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        os.environ["AWS_REGION"] = "#{AWS_REGION}#"
        os.environ.pop("AWS_DEFAULT_REGION", None)
        probe = MagicMock()
        probe.head_bucket.side_effect = ClientError(
            {"Error": {"Code": "403", "Message": "Forbidden"}, "ResponseMetadata": {"HTTPHeaders": {}}},
            "HeadBucket",
        )
        probe.get_bucket_location.side_effect = ClientError(
            {"Error": {"Code": "403", "Message": "Forbidden"}, "ResponseMetadata": {"HTTPHeaders": {}}},
            "GetBucketLocation",
        )
        with patch.object(s3_mod, "boto3") as boto:
            boto.client.return_value = probe
            self.assertEqual(s3_mod.bucket_region("bucket-cpat-cert"), "us-west-2")

    def test_resign_parses_wrong_region_url(self):
        from cpat_api.modules.reporte.utils import s3 as s3_mod

        os.environ["AWS_REGION"] = "us-east-1"
        boto_patch, factory, signer = self._patch_clients("us-west-2")
        with boto_patch as boto:
            boto.client.side_effect = factory
            out = s3_mod.resign_s3_get_url(
                "https://bucket-cpat-cert.s3.amazonaws.com/reports/Consolidado.xlsx?X-Amz-Credential=AKIA%2F20260914%2Fus-east-1%2Fs3%2Faws4_request"
            )
        self.assertIn("us-west-2", out)
        args, kwargs = signer.generate_presigned_url.call_args
        self.assertEqual(kwargs["Params"]["Bucket"], "bucket-cpat-cert")
        self.assertEqual(kwargs["Params"]["Key"], "reports/Consolidado.xlsx")


if __name__ == "__main__":
    unittest.main()
