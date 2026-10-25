from app.schemas.chat import ExternalSource
from app.services.tavily_search import TavilySearchService

class FakeTavilyClient:
    def search(self, **_: object) -> dict:
        return {"results": [{"title": "Official update", "url": "https://example.com/update", "raw_content": "The current version is 2.", "score": 0.9}, {"title": "Broken"}]}

def test_tavily_adapter_keeps_only_citable_results() -> None:
    service = object.__new__(TavilySearchService)
    service.client = FakeTavilyClient(); service.max_results = 5
    results = service.search("current version")
    assert results == [ExternalSource(title="Official update", url="https://example.com/update", excerpt="The current version is 2.", score=0.9)]
