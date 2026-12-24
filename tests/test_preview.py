from unittest import TestCase
from unittest.mock import Mock, patch

from sfjobs.preview import main, sample_jobs


def page(job_id, title, cursor=None, stamp="today"):
    response = Mock(status_code=200)
    response.json.return_value = {
        "sample": {"size": 2, "refreshed_at": stamp},
        "jobs": [{"id": job_id, "title": title, "description_text": "Use Salesforce"}],
        "next_cursor": cursor,
    }
    return response


@patch("sfjobs.preview.http_get")
class PreviewTests(TestCase):
    def test_classifies_both_pages(self, get):
        get.side_effect = [page(1, "Account Manager", "next"), page(2, "Salesforce Developer")]
        with patch("builtins.print") as output:
            main()
        self.assertEqual(get.call_args.kwargs["params"]["cursor"], "next")
        output.assert_any_call("[excluded] Account Manager")
        output.assert_any_call("US postings: 2 | Keyword hits: 2 | Ecosystem matches among hits: 1")

    def test_repeated_page(self, get):
        get.return_value = page(1, "Account Manager", "next")
        with self.assertRaises(ValueError):
            sample_jobs()

    def test_refresh_between_pages(self, get):
        get.side_effect = [page(1, "A", "next"), page(2, "B", stamp="tomorrow")]
        with self.assertRaises(ValueError):
            sample_jobs()
