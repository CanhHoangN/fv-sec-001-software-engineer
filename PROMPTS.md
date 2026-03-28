# PROMPTS.md

All prompts below are pasted **as-is** — raw, unedited, exactly as typed during development.
No prompt text has been cleaned up, polished, or rewritten before submission.

**Tool:** Cursor AI (Claude)
**Date:** 2026-03-28
**Total prompts:** 15

---

## Phase 1 — Problem Analysis & Planning

### Prompt 1
_Purpose: Read the exam spec and extract techstack, implementation approach, and key considerations._

```
Tôi đang tham gia một cuộc interview cho môi trường làm việc mới, tuy nhiên trước khi đến phòng phỏng vấn tôi cần phải pass qua được exam test.
@README.md 
Hãy đọc đề bài tại file readme.md

Tôi muốn triển khai theo hướng sử dụng AI.

Sau khi đọc đề bài tôi cần bạn đưa ra được các ý sau:
1. Techstack sử dụng
2. Hướng triển khai của bài toán
3. Những điều cần lưu ý
```

### Prompt 2
_Purpose: Create a reusable agent skill scoped to this project, embedding the exam constraints and PROMPTS.md requirement._

```
Tôi cần bạn tạo một agentskill cho project này, skill sẽ viết bằng tiếng Anh.
@input Đây là folder input mà tôi nhận được -> bao gồm file add_data.csv
Bạn sẽ cần thu thập các skill cho bài toán tương tự, kết hợp với yêu cầu của đề bài đưa ra để tạo ra skill hợp lệ, sau đó tôi sẽ review.
Hãy nhớ những điều bắt buộc quan trọng khi sử dụng options AI
```

---

## Phase 2 — Library Decision

### Prompt 3
_Purpose: Evaluate Polars vs DuckDB for a 1 GB GROUP BY aggregation workload._

```
Trước khi bước vào triển khai tôi cần bạn đánh giá thêm nên sử dụng:
Core library Polars hay DuckDB
```

### Prompt 4
_Purpose: Update the agent skill to reflect the DuckDB decision._

```
OK, bạn hãy update lại Agent Skill sử dụng DuckDB
```

### Prompt 5
_Purpose: Verify that the PROMPTS.md submission requirement is captured correctly in the skill._

```
Requirements for PROMPTS.md:

Must be a file named exactly PROMPTS.md (no other format accepted)
Paste your prompts as-is — raw, unedited, exactly as you typed them
Do not clean up, polish, or rewrite your prompts before submitting
This is not mandatory but highly valued as it demonstrates your ability to effectively leverage modern development tools.

Bạn hãy nhớ note này, xem đã có trong skill chưa?
```

---

## Phase 3 — Implementation (Step-by-Step)

### Prompt 6
_Purpose: Establish the project directory structure and skeleton files before writing any logic._

```
OK bây giờ, tôi cần triển khai theo step để tôi review, không thực hiện chạy hết tất cả step 1 lượt.
Bây giờ hãy đi vào:
Step 1: Set up project structure
```

### Prompt 7
_Purpose: Implement the DuckDB connection pattern and define AGGREGATE_SQL, TOP_CTR_SQL, TOP_CPA_SQL as named constants._

```
Triển khai, Step 2: Implement DuckDB connection and SQL queries as named constants
```

### Prompt 8
_Purpose: Confirm Steps 3–6 are already covered by the SQL constants, then implement the CLI entry point._

```
OK nếu step3-6 đã được cover thì hãy triển khai Step 7: Implement CLI with argparse
Tuy nhiên chắc chắn về điều đó
```

### Prompt 9
_Purpose: Add error handling for missing file, empty CSV, malformed rows, and zero-division edge cases._

```
Hãy triển khai Step 8: Add error handling and edge cases
```

---

## Phase 4 — Verification

### Prompt 10
_Purpose: Get a structured verification guide with runnable commands and expected outputs before writing tests._

```
OK bây giờ, tôi cần chạy verify kết quả, 
Tôi cần bạn đưa ra các bước để chạy verify + các senario để chạy xác nhận được các kết quả triển khai từ Step 1 đến hiện tại
```

### Prompt 11
_Purpose: Formalise the verification scenarios as pytest test cases in the tests/ folder._

```
OK bạn hãy ghi các senario test vừa rồi vào file senario test trong folder tests
```

### Prompt 12
_Purpose: Implement unit tests using in-memory DuckDB directly against the SQL constants._

```
Tiếp theo đến Step 9: Write tests using in-memory DuckDB with fixture CSV
```

---

## Phase 5 — Documentation & Delivery

### Prompt 13
_Purpose: Write README.md with setup instructions, CLI usage, library versions, measured processing time, and peak memory._

```
Triển khai step 10
```

### Prompt 14
_Purpose: Add a Dockerfile and Docker run instructions to README.md._

```
Tiếp theo tôi cần bạn triển khai dockerfile, và thêm options chạy bằng dockerfile vào @README.md 
```

### Prompt 15
_Purpose: Finalise PROMPTS.md by appending all remaining prompts from the session._

```
Thực hiện Step 11: Update PROMPTS.md
```
