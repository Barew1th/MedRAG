# chunker.py

import re
import hashlib
from urllib.parse import urlparse, parse_qs

from config import CHUNK_SIZE, CHUNK_OVERLAP
from text_normalization import normalize_text as _normalize_text


# ============================================================
# 1. 判斷是不是 DailyMed TXT
# ============================================================

def is_dailymed_text(text: str) -> bool:
    """
    判斷是否為目前的 DailyMed database TXT 格式。

    預期格式：

    Source URL: ...
    Book Title: ...
    Chapter: ...
    Pub Date: ...
    Version: ...
    Content: ...
    --------------------------------------------------
    """

    required_fields = [
        "Source URL:",
        "Book Title:",
        "Chapter:",
        "Pub Date:",
        "Version:",
        "Content:",
    ]

    return all(field in text for field in required_fields)


# ============================================================
# 2. 清理文字
# ============================================================


def normalize_text(text: str) -> str:
    """Keep the chunker's original single-line whitespace behavior."""
    return _normalize_text(text, preserve_paragraphs=False)


# ============================================================
# 3. 從 URL 抓出 DailyMed setid
# ============================================================

def extract_set_id(source_url: str):
    """
    例如：

    https://dailymed.nlm.nih.gov/dailymed/drugInfo.cfm?
    setid=3dd1c6d2-b054-4803-bb21-460b1b090d4c

    回傳：
    3dd1c6d2-b054-4803-bb21-460b1b090d4c
    """

    try:
        query = parse_qs(urlparse(source_url).query)
        return query.get("setid", [None])[0]
    except Exception:
        return None


# ============================================================
# 4. 對「過長的單一 Chapter」再切 chunk
# ============================================================

def split_long_content(
    text: str,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    """
    對單一 DailyMed Chapter 的 Content 做第二層切割。

    原則：
    1. Content <= chunk_size
       → 完整保留成一個 chunk

    2. Content > chunk_size
       → 才切割

    3. 優先在句號、分號、逗號等位置切，
       避免直接把英文句子從中間斬斷。

    4. 保留 overlap，讓相鄰 chunk 有部分上下文。
    """

    text = normalize_text(text)

    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("CHUNK_SIZE must be > 0")

    if overlap < 0:
        raise ValueError("CHUNK_OVERLAP must be >= 0")

    if overlap >= chunk_size:
        raise ValueError(
            "CHUNK_OVERLAP must be smaller than CHUNK_SIZE"
        )

    # 小於 chunk_size → 不切
    if len(text) <= chunk_size:
        return [text]

    chunks = []

    start = 0
    text_length = len(text)

    while start < text_length:

        hard_end = min(start + chunk_size, text_length)
        end = hard_end

        # 還沒到文章結尾時，嘗試找比較自然的切點
        if hard_end < text_length:

            segment = text[start:hard_end]

            # 不希望切點太前面
            # 至少使用 chunk_size 的 60%
            search_start = int(chunk_size * 0.60)

            tail = segment[search_start:]

            candidate_positions = []

            # 優先尋找自然語句邊界
            for separator in [
                ". ",
                "; ",
                ": ",
                ", ",
            ]:
                pos = tail.rfind(separator)

                if pos != -1:
                    candidate_positions.append(
                        search_start + pos + len(separator)
                    )

            if candidate_positions:
                best_position = max(candidate_positions)
                end = start + best_position

        chunk_text = text[start:end].strip()

        if chunk_text:
            chunks.append(chunk_text)

        # 已經到結尾
        if end >= text_length:
            break

        # 建立 overlap
        next_start = max(
            start + 1,
            end - overlap
        )

        # 避免 overlap 從單字中間開始
        next_space = text.find(
            " ",
            next_start,
            min(next_start + 80, text_length)
        )

        if next_space != -1:
            next_start = next_space + 1

        start = next_start

    return chunks


# ============================================================
# 5. 解析單一 DailyMed record
# ============================================================

def parse_dailymed_record(block: str):
    """
    將一個 DailyMed record 解析成 metadata。

    回傳例如：

    {
        "source_url": "...",
        "set_id": "...",
        "book_title": "...",
        "chapter": "...",
        "pub_date": "...",
        "version": "...",
        "content": "..."
    }
    """

    block = block.replace("\r\n", "\n")
    block = block.replace("\r", "\n")
    block = block.strip()

    pattern = re.compile(
        r"^Source URL:\s*(?P<source_url>.*?)\n"
        r"Book Title:\s*(?P<book_title>.*?)\n"
        r"Chapter:\s*(?P<chapter>.*?)\n"
        r"Pub Date:\s*(?P<pub_date>.*?)\n"
        r"Version:\s*(?P<version>.*?)\n"
        r"Content:\s*(?P<content>.*)$",
        re.DOTALL
    )

    match = pattern.match(block)

    if not match:
        return None

    data = match.groupdict()

    data["source_url"] = data["source_url"].strip()
    data["book_title"] = normalize_text(data["book_title"])
    data["chapter"] = normalize_text(data["chapter"])
    data["pub_date"] = normalize_text(data["pub_date"])
    data["version"] = normalize_text(data["version"])
    data["content"] = normalize_text(data["content"])

    data["set_id"] = extract_set_id(
        data["source_url"]
    )

    return data


# ============================================================
# 6. DailyMed 主切割函式
# ============================================================

def split_dailymed_text(
    text: str,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    """
    DailyMed TXT 專用 chunker。

    第一層：
        一個 Chapter = 一個 semantic unit

    第二層：
        Chapter Content 過長時，
        才依 CHUNK_SIZE + overlap 切割。

    每個 chunk 都保留：
        - Drug name
        - Chapter
        - Pub Date
        - Version
        - Source URL
        - set_id

    這對 RAG retrieval 很重要。
    """

    chunks = []

    text = text.replace("\r\n", "\n")
    text = text.replace("\r", "\n")

    # DailyMed 每個 record 中間是很多條 "-"
    blocks = re.split(
        r"(?m)^\s*-{10,}\s*$",
        text
    )

    record_index = 0

    for block in blocks:

        block = block.strip()

        if not block:
            continue

        record_index += 1

        record = parse_dailymed_record(block)

        # ---------------------------------------------
        # 無法解析的資料，不直接丟掉
        # ---------------------------------------------
        if record is None:

            raw_text = normalize_text(block)

            chunks.append({
                "chunk_id": f"dailymed_suspect_{record_index}",
                "type": "suspect",

                "retrieval_text": raw_text,

                # 保留舊程式相容性
                "answer": None,

                "full_text": raw_text,

                "source_url": None,
                "set_id": None,
                "book_title": None,
                "chapter": None,
                "pub_date": None,
                "version": None,

                "record_index": record_index,
                "part_index": 1,
                "total_parts": 1,
            })

            continue

        # ---------------------------------------------
        # 對 Content 做第二層 chunking
        # ---------------------------------------------

        content_parts = split_long_content(
            record["content"],
            chunk_size=chunk_size,
            overlap=overlap
        )

        if not content_parts:
            continue

        # ---------------------------------------------
        # 建立相對穩定且唯一的 record ID
        #
        # 同一藥可能有兩個同名 Chapter，
        # 所以不能只用 set_id + chapter。
        # ---------------------------------------------

        record_identity = (
            record["source_url"]
            + "\n"
            + record["chapter"]
            + "\n"
            + record["content"][:500]
        )

        record_hash = hashlib.sha1(
            record_identity.encode("utf-8")
        ).hexdigest()[:12]

        total_parts = len(content_parts)

        # ---------------------------------------------
        # 建立每一個 chunk
        # ---------------------------------------------

        for part_index, content_chunk in enumerate(
            content_parts,
            start=1
        ):

            # Retrieval text：
            #
            # embedding / BM25 建議搜尋這個欄位。
            #
            # 一定要把藥名和 Chapter 放進去，
            # 否則只 embedding Content，
            # 很容易不知道這段是在講哪個藥。
            retrieval_text = (
                f"Drug: {record['book_title']}\n"
                f"Chapter: {record['chapter']}\n"
                f"Content: {content_chunk}"
            )

            # full_text：
            #
            # 給 LLM 最後回答時使用，
            # 附完整 metadata。
            full_text = (
                f"Drug: {record['book_title']}\n"
                f"Chapter: {record['chapter']}\n"
                f"Pub Date: {record['pub_date']}\n"
                f"Version: {record['version']}\n"
                f"Source URL: {record['source_url']}\n"
                f"Content: {content_chunk}"
            )

            chunks.append({

                "chunk_id": (
                    f"dailymed_{record_hash}_"
                    f"{part_index:03d}"
                ),

                "type": "dailymed",

                # 給 retriever
                "retrieval_text": retrieval_text,

                # DailyMed 沒有 QA answer
                "answer": None,

                # 給 LLM context
                "full_text": full_text,

                # -------- Metadata --------
                "source_url": record["source_url"],
                "set_id": record["set_id"],
                "book_title": record["book_title"],
                "chapter": record["chapter"],
                "pub_date": record["pub_date"],
                "version": record["version"],

                # 原始 chapter content 的這一部分
                "content": content_chunk,

                "record_index": record_index,
                "part_index": part_index,
                "total_parts": total_parts,
            })

    return chunks


# ============================================================
# 7. 一般文章 fallback
# ============================================================

def split_article_text(
    text: str,
    chunk_size=CHUNK_SIZE,
    overlap=CHUNK_OVERLAP
):
    """
    一般文章切割：
    - 若有「==== 第 N 段 ====」標記，每 1 段對應 1 個 chunk。
      不受 CHUNK_SIZE 限制，不使用 overlap，也不拆開原始段落。
    - 若沒有此種標記，沿用原本 CHUNK_SIZE + overlap 的切割方式。
    """

    chunks = []
    # Windows 的 CRLF 換行也能辨識段落標記
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # 支援如「======================== 第 1 段 ========================」的標記
    paragraph_header = re.compile(
        r"^[ \t]*={3,}[ \t]*第[ \t]*\d+[ \t]*段[ \t]*={3,}[ \t]*$",
        re.MULTILINE
    )
    headers = list(paragraph_header.finditer(text))

    if headers:
        paragraphs = []
        for i, header in enumerate(headers):
            body_start = header.end()
            body_end = headers[i + 1].start() if i + 1 < len(headers) else len(text)
            body = normalize_text(text[body_start:body_end])
            if body:
                paragraphs.append(body)

        # 若第一個段落標記前有文章標題或前言，保留在第一段
        prefix = normalize_text(text[:headers[0].start()])
        if prefix:
            if paragraphs:
                paragraphs[0] = prefix + "\n\n" + paragraphs[0]
            else:
                paragraphs.append(prefix)

        # 每一段單獨成為一個 chunk
        parts = paragraphs
    else:
        # 不含「第 N 段」標記的文章，維持原本行為
        parts = split_long_content(
            text,
            chunk_size=chunk_size,
            overlap=overlap
        )

    for i, chunk_text in enumerate(parts, start=1):
        chunks.append({
            "chunk_id": f"article_{i}",
            "type": "article",

            "retrieval_text": chunk_text,

            "answer": None,

            "full_text": chunk_text,
        })

    return chunks


# ============================================================
# 8. 對外統一入口
# ============================================================

def build_chunks_from_text(text: str):
    """
    外部程式維持原本的呼叫方式：

        chunks = build_chunks_from_text(text)

    自動判斷是不是 DailyMed。
    """

    if is_dailymed_text(text):
        return split_dailymed_text(text)

    return split_article_text(text)