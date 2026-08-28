"""Qdrant 存储恢复逻辑的单元测试，不连接真实服务。"""
from types import SimpleNamespace

import pytest

from src.vector_store.qdrant_store import QdrantStorageError, QdrantVectorStore


class FakeEmbeddings:
    def embed_query(self, _content):
        return [0.1, 0.2, 0.3]


class FakeClient:
    def __init__(self, collection_exists=False, upsert_error=None):
        self.collection_exists = collection_exists
        self.upsert_error = upsert_error
        self.upserted_points = []

    def get_collections(self):
        collections = []
        if self.collection_exists:
            collections.append(SimpleNamespace(name="article_assistant"))
        return SimpleNamespace(collections=collections)

    def create_collection(self, **_kwargs):
        self.collection_exists = True

    def create_payload_index(self, **_kwargs):
        return None

    def upsert(self, **kwargs):
        if self.upsert_error:
            raise self.upsert_error
        self.upserted_points.extend(kwargs["points"])


def make_store(client):
    store = object.__new__(QdrantVectorStore)
    store.url = "http://localhost:6333"
    store.collection_name = "article_assistant"
    store.embeddings = FakeEmbeddings()
    store.vector_size = 3
    store.client = client
    store.langchain_store = None
    return store


def test_add_documents_recreates_missing_collection():
    client = FakeClient(collection_exists=False)
    store = make_store(client)

    added = store.add_documents([{"id": "doc-1", "content": "本地资料"}])

    assert added == 1
    assert client.collection_exists is True
    assert len(client.upserted_points) == 1


def test_add_documents_translates_rocksdb_error():
    client = FakeClient(
        collection_exists=True,
        upsert_error=RuntimeError(
            "RocksDB put_cf error: IO error: No such file or directory"
        ),
    )
    store = make_store(client)

    with pytest.raises(QdrantStorageError, match="无需删除本地原始知识文件"):
        store.add_documents([{"id": "doc-1", "content": "本地资料"}])
