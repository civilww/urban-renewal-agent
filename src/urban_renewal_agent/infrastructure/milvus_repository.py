"""Milvus adapter that stores vectors and stable MySQL lookup keys, never source text."""

from __future__ import annotations

from typing import Any

from urban_renewal_agent.config import MilvusSettings
from urban_renewal_agent.domain.vector_models import (
    BGE_SMALL_ZH_DIMENSION,
    VectorHit,
    VectorRecord,
    VectorSearchCriteria,
)


class MilvusUnavailableError(RuntimeError):
    """Raised when the external vector service cannot safely serve a request."""


class MilvusVectorRepository:
    """Create one fixed-schema collection and expose vector upsert and recall operations."""

    def __init__(
        self,
        settings: MilvusSettings,
        *,
        client: Any | None = None,
        data_types: Any | None = None,
        control_client: Any | None = None,
    ) -> None:
        self._settings = settings
        self._client = client
        self._data_types = data_types
        self._control_client = control_client

    def ensure_database(self) -> None:
        """Create the configured project database from Milvus `default` when it is absent."""

        if self._settings.database == "default":
            return
        if self._client is not None and self._control_client is None:
            return
        control_client = self._get_control_client()
        try:
            if self._settings.database not in control_client.list_databases():
                control_client.create_database(db_name=self._settings.database)
        except Exception as error:
            raise MilvusUnavailableError("Milvus database setup failed") from error
    def ensure_collection(self) -> None:
        """Create the BGE collection and its exact FLAT/COSINE index when absent."""

        self.ensure_database()
        client = self._get_client()
        try:
            if client.has_collection(collection_name=self._settings.collection):
                return
            schema = client.create_schema(auto_id=False, enable_dynamic_field=False)
            data_types = self._get_data_types()
            schema.add_field("chunk_id", data_types.VARCHAR, is_primary=True, max_length=64)
            schema.add_field("document_id", data_types.VARCHAR, max_length=64)
            schema.add_field("document_version_id", data_types.VARCHAR, max_length=64)
            schema.add_field("city", data_types.VARCHAR, max_length=128)
            schema.add_field("document_type", data_types.VARCHAR, max_length=64)
            schema.add_field("document_status", data_types.VARCHAR, max_length=32)
            schema.add_field("embedding", data_types.FLOAT_VECTOR, dim=self._dimension())
            index_params = client.prepare_index_params()
            index_params.add_index(
                field_name="embedding",
                index_type="FLAT",
                metric_type="COSINE",
                params={},
            )
            client.create_collection(
                collection_name=self._settings.collection,
                schema=schema,
                index_params=index_params,
            )
        except ValueError:
            raise
        except Exception as error:
            raise MilvusUnavailableError("Milvus collection setup failed") from error

    def upsert(self, records: list[VectorRecord]) -> None:
        """Write metadata and vectors, keeping source content exclusively in MySQL."""

        if not records:
            return
        for record in records:
            if len(record.embedding) != self._dimension():
                raise ValueError("record embedding dimension does not match Milvus settings")
        payload = [
            {
                "chunk_id": record.chunk_id,
                "document_id": record.document_id,
                "document_version_id": record.document_version_id,
                "city": record.city,
                "document_type": record.document_type,
                "document_status": record.document_status,
                "embedding": list(record.embedding),
            }
            for record in records
        ]
        try:
            client = self._get_client()
            client.upsert(collection_name=self._settings.collection, data=payload)
            client.flush(collection_name=self._settings.collection)
        except Exception as error:
            raise MilvusUnavailableError("Milvus vector upsert failed") from error

    def search(self, criteria: VectorSearchCriteria) -> list[VectorHit]:
        """Return nearest chunk identifiers and stored filter fields for a safe query scope."""

        if len(criteria.query_embedding) != self._dimension():
            raise ValueError("query embedding dimension does not match Milvus settings")
        try:
            results = self._get_client().search(
                collection_name=self._settings.collection,
                data=[list(criteria.query_embedding)],
                filter=_city_filter(criteria.cities),
                limit=criteria.limit,
                output_fields=[
                    "chunk_id",
                    "document_id",
                    "document_version_id",
                    "city",
                    "document_type",
                    "document_status",
                ],
            )
        except Exception as error:
            raise MilvusUnavailableError("Milvus semantic search failed") from error
        return [_row_to_hit(row) for row in (results[0] if results else [])]

    def _dimension(self) -> int:
        """Reject an accidental collection/model mismatch before external I/O happens."""

        if self._settings.vector_dim != BGE_SMALL_ZH_DIMENSION:
            raise ValueError(
                f"MILVUS_VECTOR_DIM must be {BGE_SMALL_ZH_DIMENSION} for BAAI/bge-small-zh-v1.5"
            )
        return self._settings.vector_dim

    def _get_client(self) -> Any:
        """Build the real client lazily so unit tests require no Milvus installation or service."""

        if self._client is not None:
            return self._client
        try:
            from pymilvus import MilvusClient
        except ImportError as error:
            raise MilvusUnavailableError("pymilvus is not installed") from error
        self._client = MilvusClient(uri=self._settings.uri, db_name=self._settings.database)
        return self._client

    def _get_control_client(self) -> Any:
        """Connect to Milvus `default`, the management database used to create project databases."""

        if self._control_client is not None:
            return self._control_client
        try:
            from pymilvus import MilvusClient
        except ImportError as error:
            raise MilvusUnavailableError("pymilvus is not installed") from error
        self._control_client = MilvusClient(uri=self._settings.uri, db_name="default")
        return self._control_client
    def _get_data_types(self) -> Any:
        """Load pymilvus types only when a real collection schema is being built."""

        if self._data_types is not None:
            return self._data_types
        try:
            from pymilvus import DataType
        except ImportError as error:
            raise MilvusUnavailableError("pymilvus is not installed") from error
        self._data_types = DataType
        return self._data_types


def _city_filter(cities: tuple[str, ...]) -> str:
    """Create a quoted Milvus filter from trusted scope values without interpolation risk."""

    quoted = ", ".join(f'"{_escape_filter_value(city)}"' for city in cities)
    return f"city in [{quoted}] and document_status == \"active\""


def _escape_filter_value(value: str) -> str:
    """Escape the two characters that could alter a quoted Milvus expression."""

    return value.replace("\\", "\\\\").replace('"', '\\"')


def _row_to_hit(row: dict[str, Any]) -> VectorHit:
    """Map the Milvus response format to a stable, source-linked domain result."""

    entity = row.get("entity", {})
    chunk_id = str(entity.get("chunk_id") or row.get("id"))
    if not chunk_id or chunk_id == "None":
        raise ValueError("Milvus hit did not contain chunk_id")
    return VectorHit(
        chunk_id=chunk_id,
        score=float(row.get("distance", 0.0)),
        document_id=str(entity.get("document_id", "")),
        document_version_id=str(entity.get("document_version_id", "")),
        city=str(entity.get("city", "")),
        document_type=str(entity.get("document_type", "")),
        document_status=str(entity.get("document_status", "")),
    )
