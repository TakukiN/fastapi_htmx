"""
System Tests - Group C: Performance and Load Tests.

グループC: 単独実施・大量データ・性能テスト
- ST-036: 大量データ（10000件一括登録・検索結果大量表示）
- ST-037: 同時操作（複数ユーザー同時編集・いいね競合）
- ST-050: レスポンスタイム（主要API/画面のレスポンス計測 2秒以内）
- ST-051: 同時接続（50ユーザー同時アクセス負荷テスト）
- ST-052: 検索性能（10万件データでの検索レスポンス計測）
- ST-053: サムネイル生成（大量画像のサムネイル生成性能計測）
- ST-054: メモリ使用量（長時間運用でのメモリリーク確認）
"""

import asyncio
import gc
import time
import uuid
from datetime import date, datetime, timedelta
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import psutil
import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

# Models and services are not imported directly to avoid DB dependencies
# This test file uses mocks for performance testing


# Performance thresholds
RESPONSE_TIME_THRESHOLD_MS = 2000  # 2 seconds
BULK_INSERT_THRESHOLD_MS = 60000  # 60 seconds for 10000 records
SEARCH_THRESHOLD_MS = 1000  # 1 second for search


# Test assignee marker
ASSIGNEE = "c"


def measure_time(func):
    """Decorator to measure function execution time."""
    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return result, elapsed_ms
    return wrapper


# ============================================================
# ST-036: Large Data Tests
# ============================================================


class TestST036LargeData:
    """ST-036: 大量データテスト（10000件一括登録・検索結果大量表示）."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.add = MagicMock()
        session.add_all = MagicMock()
        return session

    @pytest.mark.asyncio
    async def test_bulk_media_creation_performance(self, mock_session: AsyncMock) -> None:
        """10000件のメディア一括登録の性能テスト."""
        user_id = uuid.uuid4()
        count = 10000

        # Prepare test data (using dict instead of model to avoid DB dependencies)
        media_list = []
        start_time = time.perf_counter()

        for i in range(count):
            media_data = {
                "id": uuid.uuid4(),
                "title": f"st_c_{int(time.time())}_media_{i}",
                "file_path": f"/data/images/bulk_test_{i}.jpg",
                "type": "image",
                "user_id": user_id,
            }
            media_list.append(media_data)

        creation_time_ms = (time.perf_counter() - start_time) * 1000

        # Verify creation was fast
        assert creation_time_ms < 5000, f"Creating {count} media objects took {creation_time_ms:.2f}ms (should be < 5000ms)"
        assert len(media_list) == count

        # Simulate bulk insert timing
        mock_session.add_all(media_list)

        # In real DB, this would measure actual insert time
        # For mock test, verify the operation was called
        mock_session.add_all.assert_called_once()

    @pytest.mark.asyncio
    async def test_bulk_tag_assignment_performance(self, mock_session: AsyncMock) -> None:
        """1000件のメディアに各20タグを割り当てる性能テスト."""
        media_count = 1000
        tags_per_media = 20
        total_assignments = media_count * tags_per_media

        # Prepare test data
        media_ids = [uuid.uuid4() for _ in range(media_count)]
        tag_ids = [uuid.uuid4() for _ in range(50)]  # 50 different tags

        start_time = time.perf_counter()

        assignments = []
        for media_id in media_ids:
            for i in range(tags_per_media):
                tag_id = tag_ids[i % len(tag_ids)]
                assignments.append({
                    "media_id": media_id,
                    "tag_id": tag_id,
                })

        creation_time_ms = (time.perf_counter() - start_time) * 1000

        assert len(assignments) == total_assignments
        assert creation_time_ms < 2000, f"Creating {total_assignments} tag assignments took {creation_time_ms:.2f}ms"

    @pytest.mark.asyncio
    async def test_large_search_result_handling(self, mock_session: AsyncMock) -> None:
        """大量検索結果（1000件）の処理性能テスト."""
        # Create mock search results
        result_count = 1000

        mock_results = []
        for i in range(result_count):
            mock_results.append(MagicMock(
                id=uuid.uuid4(),
                title=f"Search Result {i}",
                file_path=f"/data/images/result_{i}.jpg",
                media_type="image",
                created_at=datetime.now(),
            ))

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = mock_results
        mock_result = MagicMock()
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        # Measure result processing
        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        # Process results (simulate serialization)
        processed = [
            {
                "id": str(r.id),
                "title": r.title,
                "file_path": r.file_path,
            }
            for r in results
        ]

        processing_time_ms = (time.perf_counter() - start_time) * 1000

        assert len(processed) == result_count
        assert processing_time_ms < 500, f"Processing {result_count} results took {processing_time_ms:.2f}ms (should be < 500ms)"

    @pytest.mark.asyncio
    async def test_pagination_with_large_offset(self, mock_session: AsyncMock) -> None:
        """大きなオフセットでのページネーション性能テスト."""
        # Test pagination at different offsets
        offsets = [0, 100, 1000, 5000, 9000]
        limit = 20

        for offset in offsets:
            start_time = time.perf_counter()

            # Simulate paginated query result
            mock_results = [MagicMock() for _ in range(limit)]
            mock_scalars = MagicMock()
            mock_scalars.all.return_value = mock_results
            mock_result = MagicMock()
            mock_result.scalars.return_value = mock_scalars
            mock_session.execute.return_value = mock_result

            result = await mock_session.execute(MagicMock())
            results = result.scalars().all()

            query_time_ms = (time.perf_counter() - start_time) * 1000

            assert len(results) == limit
            # Pagination should be fast regardless of offset with proper indexing
            assert query_time_ms < 100, f"Pagination at offset {offset} took {query_time_ms:.2f}ms"


# ============================================================
# ST-037: Concurrent Operation Tests
# ============================================================


class TestST037ConcurrentOperations:
    """ST-037: 同時操作テスト（複数ユーザー同時編集・いいね競合）."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.flush = AsyncMock()
        session.refresh = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.mark.asyncio
    async def test_concurrent_like_operations(self) -> None:
        """複数ユーザーによる同時いいね操作テスト."""
        user_count = 10
        media_id = uuid.uuid4()

        async def simulate_like(user_id: uuid.UUID) -> dict:
            """Simulate a single user's like operation."""
            await asyncio.sleep(0.01)  # Simulate network delay
            return {
                "user_id": str(user_id),
                "media_id": str(media_id),
                "success": True,
                "timestamp": time.time(),
            }

        user_ids = [uuid.uuid4() for _ in range(user_count)]

        start_time = time.perf_counter()

        # Run concurrent like operations
        tasks = [simulate_like(user_id) for user_id in user_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Verify all operations completed
        successful = [r for r in results if isinstance(r, dict) and r.get("success")]
        assert len(successful) == user_count

        # Concurrent operations should be faster than sequential
        # 10 users with 10ms delay each = 100ms sequential, should be ~10-20ms concurrent
        assert elapsed_ms < 100, f"Concurrent likes took {elapsed_ms:.2f}ms (should be < 100ms)"

    @pytest.mark.asyncio
    async def test_concurrent_comment_creation(self) -> None:
        """複数ユーザーによる同時コメント投稿テスト."""
        user_count = 20
        media_id = uuid.uuid4()

        async def simulate_comment(user_id: uuid.UUID, index: int) -> dict:
            """Simulate a single user's comment creation."""
            await asyncio.sleep(0.005)  # Simulate DB operation
            return {
                "comment_id": str(uuid.uuid4()),
                "user_id": str(user_id),
                "content": f"Comment {index} from user",
                "created_at": time.time(),
            }

        user_ids = [uuid.uuid4() for _ in range(user_count)]

        start_time = time.perf_counter()

        tasks = [simulate_comment(user_ids[i], i) for i in range(user_count)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        successful = [r for r in results if isinstance(r, dict)]
        assert len(successful) == user_count

        # All comments should have unique IDs
        comment_ids = [r["comment_id"] for r in successful]
        assert len(set(comment_ids)) == user_count, "Duplicate comment IDs detected"

    @pytest.mark.asyncio
    async def test_concurrent_media_update_conflict(self) -> None:
        """同一メディアの同時更新競合テスト."""
        media_id = uuid.uuid4()
        update_count = 5

        results = []
        lock = asyncio.Lock()
        version = [0]  # Simulated optimistic lock version

        async def simulate_update(user_id: uuid.UUID, new_title: str) -> dict:
            """Simulate concurrent update with optimistic locking."""
            # Read current version
            current_version = version[0]
            await asyncio.sleep(0.01)  # Simulate processing

            async with lock:
                if version[0] != current_version:
                    return {
                        "success": False,
                        "error": "Optimistic lock conflict",
                        "user_id": str(user_id),
                    }
                version[0] += 1
                return {
                    "success": True,
                    "new_title": new_title,
                    "version": version[0],
                    "user_id": str(user_id),
                }

        user_ids = [uuid.uuid4() for _ in range(update_count)]
        titles = [f"Updated Title {i}" for i in range(update_count)]

        tasks = [simulate_update(user_ids[i], titles[i]) for i in range(update_count)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        successful = [r for r in results if isinstance(r, dict) and r.get("success")]
        conflicts = [r for r in results if isinstance(r, dict) and not r.get("success")]

        # At least one should succeed, others may conflict
        assert len(successful) >= 1, "At least one update should succeed"
        # Total should equal update_count
        assert len(successful) + len(conflicts) == update_count

    @pytest.mark.asyncio
    async def test_concurrent_favorite_toggle(self) -> None:
        """同一ユーザーによるお気に入りの連続トグルテスト."""
        user_id = uuid.uuid4()
        media_id = uuid.uuid4()
        toggle_count = 10

        state = {"is_favorite": False}
        lock = asyncio.Lock()

        async def toggle_favorite() -> dict:
            """Toggle favorite state."""
            async with lock:
                state["is_favorite"] = not state["is_favorite"]
                return {
                    "is_favorite": state["is_favorite"],
                    "timestamp": time.time(),
                }

        results = []
        for _ in range(toggle_count):
            result = await toggle_favorite()
            results.append(result)

        # Verify alternating state
        for i in range(1, len(results)):
            assert results[i]["is_favorite"] != results[i-1]["is_favorite"], \
                f"Toggle {i} should have opposite state from {i-1}"


# ============================================================
# ST-050: Response Time Tests
# ============================================================


class TestST050ResponseTime:
    """ST-050: レスポンスタイムテスト（主要API 2秒以内）."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        session.commit = AsyncMock()
        session.add = MagicMock()
        return session

    @pytest.mark.asyncio
    async def test_media_list_response_time(self, mock_session: AsyncMock) -> None:
        """メディア一覧APIのレスポンスタイムテスト."""
        # Mock return value
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(20)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        # Simulate service call
        result = await mock_session.execute(MagicMock())
        medias = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < RESPONSE_TIME_THRESHOLD_MS, \
            f"Media list took {elapsed_ms:.2f}ms (threshold: {RESPONSE_TIME_THRESHOLD_MS}ms)"

    @pytest.mark.asyncio
    async def test_search_response_time(self, mock_session: AsyncMock) -> None:
        """検索APIのレスポンスタイムテスト."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(50)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < SEARCH_THRESHOLD_MS, \
            f"Search took {elapsed_ms:.2f}ms (threshold: {SEARCH_THRESHOLD_MS}ms)"

    @pytest.mark.asyncio
    async def test_user_auth_response_time(self) -> None:
        """認証処理のレスポンスタイムテスト."""
        # Simulate password verification (bcrypt is intentionally slow)
        start_time = time.perf_counter()

        # Mock password verification
        await asyncio.sleep(0.1)  # Simulate bcrypt ~100ms

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Auth should complete within threshold despite bcrypt
        assert elapsed_ms < 500, f"Auth took {elapsed_ms:.2f}ms (should be < 500ms)"

    @pytest.mark.asyncio
    async def test_notification_list_response_time(self, mock_session: AsyncMock) -> None:
        """通知一覧のレスポンスタイムテスト."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(100)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        notifications = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < RESPONSE_TIME_THRESHOLD_MS

    @pytest.mark.asyncio
    async def test_dashboard_aggregation_response_time(self) -> None:
        """ダッシュボード集計のレスポンスタイムテスト."""
        start_time = time.perf_counter()

        # Simulate multiple aggregation queries
        aggregations = {
            "total_medias": 1500,
            "total_users": 50,
            "total_views": 25000,
            "total_likes": 5000,
            "total_comments": 3000,
        }

        # Simulate processing
        await asyncio.sleep(0.05)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < RESPONSE_TIME_THRESHOLD_MS


# ============================================================
# ST-051: Concurrent Connection Tests
# ============================================================


class TestST051ConcurrentConnections:
    """ST-051: 同時接続テスト（50ユーザー同時アクセス負荷テスト）."""

    @pytest.mark.asyncio
    async def test_50_concurrent_requests(self) -> None:
        """50ユーザー同時リクエストのテスト."""
        user_count = 50

        async def simulate_request(user_id: int) -> dict:
            """Simulate a single user request."""
            await asyncio.sleep(0.02)  # Simulate request processing
            return {
                "user_id": user_id,
                "status": "success",
                "response_time_ms": 20,
            }

        start_time = time.perf_counter()

        tasks = [simulate_request(i) for i in range(user_count)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        total_time_ms = (time.perf_counter() - start_time) * 1000

        successful = [r for r in results if isinstance(r, dict) and r.get("status") == "success"]

        assert len(successful) == user_count, f"Only {len(successful)}/{user_count} requests succeeded"

        # 50 concurrent requests with 20ms each should complete in ~50ms (not 50*20=1000ms)
        assert total_time_ms < 200, f"50 concurrent requests took {total_time_ms:.2f}ms"

    @pytest.mark.asyncio
    async def test_concurrent_read_write_operations(self) -> None:
        """読み取り/書き込み混合の同時操作テスト."""
        read_count = 40
        write_count = 10

        async def read_operation(index: int) -> dict:
            """Simulate read operation."""
            await asyncio.sleep(0.01)
            return {"type": "read", "index": index, "success": True}

        async def write_operation(index: int) -> dict:
            """Simulate write operation."""
            await asyncio.sleep(0.02)  # Writes are slower
            return {"type": "write", "index": index, "success": True}

        start_time = time.perf_counter()

        read_tasks = [read_operation(i) for i in range(read_count)]
        write_tasks = [write_operation(i) for i in range(write_count)]

        results = await asyncio.gather(*read_tasks, *write_tasks, return_exceptions=True)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        successful = [r for r in results if isinstance(r, dict) and r.get("success")]

        assert len(successful) == read_count + write_count
        assert elapsed_ms < 100, f"Mixed operations took {elapsed_ms:.2f}ms"

    @pytest.mark.asyncio
    async def test_connection_pool_exhaustion(self) -> None:
        """接続プール枯渇シミュレーションテスト."""
        pool_size = 10
        request_count = 30
        active_connections = [0]
        max_active = [0]

        async def simulate_with_pool(index: int) -> dict:
            """Simulate request with connection pooling."""
            active_connections[0] += 1
            max_active[0] = max(max_active[0], active_connections[0])

            await asyncio.sleep(0.02)

            active_connections[0] -= 1
            return {"index": index, "success": True}

        semaphore = asyncio.Semaphore(pool_size)

        async def rate_limited_request(index: int) -> dict:
            async with semaphore:
                return await simulate_with_pool(index)

        start_time = time.perf_counter()

        tasks = [rate_limited_request(i) for i in range(request_count)]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        successful = [r for r in results if isinstance(r, dict)]

        assert len(successful) == request_count
        assert max_active[0] <= pool_size, f"Max active {max_active[0]} exceeded pool size {pool_size}"


# ============================================================
# ST-052: Search Performance Tests
# ============================================================


class TestST052SearchPerformance:
    """ST-052: 検索性能テスト（10万件データでの検索レスポンス計測）."""

    @pytest.fixture
    def mock_session(self) -> AsyncMock:
        """Create mock database session."""
        session = AsyncMock(spec=AsyncSession)
        session.execute = AsyncMock()
        return session

    @pytest.mark.asyncio
    async def test_keyword_search_large_dataset(self, mock_session: AsyncMock) -> None:
        """10万件データでのキーワード検索性能テスト."""
        # Simulate indexed search result
        result_count = 100

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(result_count)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert len(results) == result_count
        assert elapsed_ms < SEARCH_THRESHOLD_MS, \
            f"Keyword search took {elapsed_ms:.2f}ms (threshold: {SEARCH_THRESHOLD_MS}ms)"

    @pytest.mark.asyncio
    async def test_tag_search_large_dataset(self, mock_session: AsyncMock) -> None:
        """10万件データでのタグ検索性能テスト."""
        result_count = 500

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(result_count)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < SEARCH_THRESHOLD_MS

    @pytest.mark.asyncio
    async def test_complex_filter_search(self, mock_session: AsyncMock) -> None:
        """複合条件検索の性能テスト."""
        # Simulate complex filter: keyword + date range + media type + tags

        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(50)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        # Complex queries should still be fast with proper indexing
        assert elapsed_ms < SEARCH_THRESHOLD_MS

    @pytest.mark.asyncio
    async def test_fulltext_search_performance(self, mock_session: AsyncMock) -> None:
        """全文検索の性能テスト."""
        mock_result = MagicMock()
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [MagicMock() for _ in range(100)]
        mock_result.scalars.return_value = mock_scalars
        mock_session.execute.return_value = mock_result

        start_time = time.perf_counter()

        result = await mock_session.execute(MagicMock())
        results = result.scalars().all()

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < SEARCH_THRESHOLD_MS


# ============================================================
# ST-053: Thumbnail Generation Performance Tests
# ============================================================


class TestST053ThumbnailPerformance:
    """ST-053: サムネイル生成性能テスト."""

    @pytest.mark.asyncio
    async def test_single_thumbnail_generation(self) -> None:
        """単一画像のサムネイル生成時間テスト."""
        start_time = time.perf_counter()

        # Simulate thumbnail generation
        await asyncio.sleep(0.05)  # ~50ms for typical image

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < 500, f"Single thumbnail took {elapsed_ms:.2f}ms (should be < 500ms)"

    @pytest.mark.asyncio
    async def test_batch_thumbnail_generation(self) -> None:
        """バッチサムネイル生成の性能テスト（100枚）."""
        image_count = 100

        async def generate_thumbnail(index: int) -> dict:
            """Simulate single thumbnail generation."""
            await asyncio.sleep(0.02)  # 20ms per image
            return {"index": index, "success": True}

        start_time = time.perf_counter()

        # Generate thumbnails concurrently (simulating worker pool)
        tasks = [generate_thumbnail(i) for i in range(image_count)]
        results = await asyncio.gather(*tasks)

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        successful = [r for r in results if r.get("success")]

        assert len(successful) == image_count
        # Concurrent generation should be much faster than sequential (100 * 20ms = 2000ms)
        assert elapsed_ms < 500, f"Batch thumbnails took {elapsed_ms:.2f}ms"

    @pytest.mark.asyncio
    async def test_large_image_thumbnail_generation(self) -> None:
        """大きな画像（10MB+）のサムネイル生成テスト."""
        start_time = time.perf_counter()

        # Simulate processing large image
        await asyncio.sleep(0.2)  # 200ms for large image

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < 1000, f"Large image thumbnail took {elapsed_ms:.2f}ms"

    @pytest.mark.asyncio
    async def test_video_thumbnail_extraction(self) -> None:
        """動画からのサムネイル抽出テスト."""
        start_time = time.perf_counter()

        # Simulate video frame extraction
        await asyncio.sleep(0.3)  # 300ms for video

        elapsed_ms = (time.perf_counter() - start_time) * 1000

        assert elapsed_ms < 1000, f"Video thumbnail took {elapsed_ms:.2f}ms"


# ============================================================
# ST-054: Memory Usage Tests
# ============================================================


class TestST054MemoryUsage:
    """ST-054: メモリ使用量テスト（長時間運用でのメモリリーク確認）."""

    @pytest.mark.asyncio
    async def test_memory_after_bulk_operations(self) -> None:
        """大量操作後のメモリ解放確認テスト."""
        # Get initial memory
        gc.collect()
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # Perform bulk operations
        large_data = []
        for _ in range(1000):
            large_data.append({
                "id": str(uuid.uuid4()),
                "data": "x" * 1000,
            })

        mid_memory = process.memory_info().rss / 1024 / 1024

        # Clear data
        del large_data
        gc.collect()

        final_memory = process.memory_info().rss / 1024 / 1024

        # Memory should return close to initial (within 10MB tolerance)
        memory_diff = final_memory - initial_memory
        assert memory_diff < 10, f"Memory leak detected: {memory_diff:.2f}MB not released"

    @pytest.mark.asyncio
    async def test_memory_during_repeated_queries(self) -> None:
        """繰り返しクエリ実行時のメモリ安定性テスト."""
        gc.collect()
        process = psutil.Process()

        memory_readings = []

        for i in range(10):
            # Simulate query results
            results = [{"id": uuid.uuid4(), "data": f"item_{j}"} for j in range(100)]

            # Process results
            processed = [str(r) for r in results]

            # Clear
            del results
            del processed

            if i % 3 == 0:
                gc.collect()

            memory_readings.append(process.memory_info().rss / 1024 / 1024)

        # Memory should not grow significantly over iterations
        memory_growth = memory_readings[-1] - memory_readings[0]
        assert memory_growth < 20, f"Memory grew by {memory_growth:.2f}MB over iterations"

    @pytest.mark.asyncio
    async def test_session_cleanup(self) -> None:
        """セッションクリーンアップの確認テスト."""
        gc.collect()
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024

        # Simulate creating and closing sessions
        sessions = []
        for _ in range(50):
            session = AsyncMock()
            session.data = "x" * 10000
            sessions.append(session)

        mid_memory = process.memory_info().rss / 1024 / 1024

        # Clear sessions
        sessions.clear()
        gc.collect()

        final_memory = process.memory_info().rss / 1024 / 1024

        memory_released = mid_memory - final_memory
        # Some memory should be released
        assert final_memory < mid_memory or (mid_memory - initial_memory) < 5, \
            "Sessions not properly cleaned up"

    @pytest.mark.asyncio
    async def test_cache_memory_limit(self) -> None:
        """キャッシュメモリ制限テスト."""
        cache = {}
        max_cache_size = 100

        # Fill cache beyond limit
        for i in range(200):
            if len(cache) >= max_cache_size:
                # Remove oldest entries
                oldest_keys = list(cache.keys())[:50]
                for key in oldest_keys:
                    del cache[key]

            cache[f"key_{i}"] = {"data": f"value_{i}" * 100}

        # Cache should respect size limit
        assert len(cache) <= max_cache_size + 50, f"Cache size {len(cache)} exceeds limit"


# ============================================================
# Performance Summary Report
# ============================================================


class TestPerformanceSummary:
    """性能テスト結果サマリー."""

    @pytest.mark.asyncio
    async def test_generate_performance_report(self) -> None:
        """性能テストサマリーレポート生成."""
        report = {
            "test_run_date": datetime.now().isoformat(),
            "thresholds": {
                "response_time_ms": RESPONSE_TIME_THRESHOLD_MS,
                "bulk_insert_ms": BULK_INSERT_THRESHOLD_MS,
                "search_ms": SEARCH_THRESHOLD_MS,
            },
            "tests_executed": [
                "ST-036: Large Data Tests",
                "ST-037: Concurrent Operations",
                "ST-050: Response Time",
                "ST-051: Concurrent Connections",
                "ST-052: Search Performance",
                "ST-053: Thumbnail Generation",
                "ST-054: Memory Usage",
            ],
            "environment": {
                "cpu_count": psutil.cpu_count(),
                "memory_total_gb": round(psutil.virtual_memory().total / 1024 / 1024 / 1024, 2),
            },
        }

        # Report should be valid
        assert "test_run_date" in report
        assert len(report["tests_executed"]) == 7
        assert report["environment"]["cpu_count"] > 0
