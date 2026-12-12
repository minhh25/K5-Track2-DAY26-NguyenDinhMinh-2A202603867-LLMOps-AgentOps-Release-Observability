# Báo cáo Day 26 — Quy trình phát hành trợ lý vận hành LogiX-VN

## 1. Thông tin và phạm vi thực hiện

Họ tên: Nguyễn Đình Minh. Mã học viên: **2A202603867**.

Repository: [K5-Track2-DAY26-NguyenDinhMinh-2A202603867-LLMOps-AgentOps-Release-Observability](https://github.com/minhh25/K5-Track2-DAY26-NguyenDinhMinh-2A202603867-LLMOps-AgentOps-Release-Observability).

Bài chạy trên macOS, Python 3.11 trong `.venv`, ngày 12/12/2026. Bộ ticket chính có 20 mẫu, version `ds-bf793ea22c`. MSSV được giữ cố định trong `student.yaml`, vì nó quyết định bộ ticket và hotfix của bài. Mock LLM sử dụng hạt giống cố định theo ticket; nhờ đó có thể chạy lại để kiểm tra thay đổi do bundle gây ra.

Bài đã hoàn thành luồng chạy cục bộ và kết nối Langfuse EU/Gemini. Bốn ví dụ ADK chạy thành công; 290 trace ticket từ các lượt eval và phát hành đã được đọc lại qua API để xác nhận đã lưu. Các lượt eval riêng, CP3, bốn lần release và eval peak đã chạy với tracing bật, có `traced: true` và trace id từng ticket; các report cũ giữ nguyên bằng chứng chạy offline ban đầu. PR v2 #1 đã chạy GitHub Actions thành công; ảnh check xanh đã được lưu. PR hotfix #2 đã có check đỏ đúng do regression và được giữ chưa merge. Đã lưu ảnh các trace ticket được phân tích; đã có ảnh lọc version v1; còn đưa báo cáo/bằng chứng lên repo và nộp link LMS.

## 2. CP1 — Agent ADK và tracing

`src/part1_adk_tracing.py` đã được hoàn thiện: bật instrumentation, đăng ký `say_hello`, yêu cầu agent dùng tool để chào, đặt tên trace `hello-agent-request`, thêm tag `google-adk`, `cookbook` và metadata `example=named-trace`.

Trong pipeline, `researcher` lưu nội dung vào `research_facts`; `writer` nhận nội dung đó qua `{research_facts}`. Các cạnh nối theo thứ tự `START → researcher → writer`. Ở ví dụ cuối, trace id được tạo trước bằng `Langfuse.create_trace_id()` và dùng lại khi gửi score `user-feedback=1`, kiểu `NUMERIC`, comment `The answer was helpful.`.

Ví dụ 2 dùng `run_async()` để vòng chạy agent tiếp tục trong context đang được `propagate_attributes` quản lý. Vòng `run()` đồng bộ sử dụng luồng thực thi riêng, nên attributes có thể không đi vào span như mong đợi.

Test `tests/test_adk_offline.py` chạy Runner và Workflow thật của ADK với model thay thế cục bộ. Test kiểm tra ba lượt gọi tool, nội dung nghiên cứu đi vào instruction của writer và score dùng cùng trace id với observation. Test này đã đạt. Sau khi cấu hình key, script thật cũng chạy thành công qua Gemini và gửi trace lên Langfuse EU; log ở [cp1-live.txt](../../submission/evidence/cp1-live.txt). Log thiếu key ban đầu được giữ lại để đối chiếu quá trình cấu hình.



| Ví dụ | Trace id |
|---|---|
| Example 1 — tool say_hello | [e3ce7881da6f7cebc74e66dda8052814](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/e3ce7881da6f7cebc74e66dda8052814) |
| Example 2 — hello-agent-request | [243206fddddd2afcc6fcaf48003b479b](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/243206fddddd2afcc6fcaf48003b479b) |
| Example 3 — researcher → writer | [f18220423a72660cc7fc403f2b596c1c](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/f18220423a72660cc7fc403f2b596c1c) |
| Example 4 — adk-request, user-feedback = 1 | [1c387861b9d84c24129811871215ddb8](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/1c387861b9d84c24129811871215ddb8) |

Link mở được khi đăng nhập tài khoản có quyền trong project; các ảnh chụp được lưu trong repo để người chấm đối chiếu mà không cần quyền truy cập project.

Ảnh chụp từ giao diện Langfuse:

- [Example 1 — tool say_hello](../../submission/evidence/cp1-example1-tool.png).
- [Example 2 — hai tag google-adk và cookbook](../../submission/evidence/cp1-example2-tags.png). Ảnh [Metadata](../../submission/evidence/cp1-example2-metadata.png) hiển thị `example = named-trace`, tên `hello-agent-request` và hai tag.
- [Example 3 — researcher và writer](../../submission/evidence/cp1-example3-pipeline.png).
- [Example 4 — score user-feedback = 1](../../submission/evidence/cp1-example4-score.png).

## 3. CP2 — Bundle và baseline

Digest v1: `sha256:417e8368e80dc27a`.

Digest chỉ bao gồm `model`, `params`, `prompt`, `tools` nếu các trường đó có mặt. Nội dung được chuẩn hóa thành JSON với key sắp xếp ở mọi cấp rồi băm SHA-256; lấy 16 ký tự hex đầu và thêm tiền tố `sha256:`. Thay tên, mô tả hoặc commit message không làm đổi hành vi nên không làm đổi digest. Thứ tự phần tử trong danh sách tool vẫn có ý nghĩa và được giữ nguyên.

Baseline đạt score **63,33%**, trong đó category **90%**, priority **40%**, escalate **60%**. JSON hợp lệ **95%**, tool error **0%**, p95 **1084,5 ms**, chi phí **0,000064 USD/ticket**. Trường yếu nhất là priority: chỉ đúng 8/20 ticket.

Hai ví dụ rõ nhất trong [baseline-v1.json](../../submission/reports/baseline-v1.json):

| Ticket | Priority trong v1 | Priority đúng | Biểu hiện |
|---|---|---|---|
| T002 | P3 | P2 | Sai địa chỉ khiến đơn bị giữ nhưng bị xếp ưu tiên thấp |
| T003 | P3 | P1 | Giao trễ 5 ngày nhưng bị xếp ưu tiên thấp |

Ở v2, cùng hai ticket này lần lượt được trả về P2 và P1. Trace v1: [T002](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/11eb9eb5609c8e5c7ec6a4cfafa95218), [T003](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/910c42f6df9929458337b20a7b859949). Cả hai trace đã được đối chiếu lại trên Langfuse.

Version đăng ký là bất biến; nhãn `production` có thể chuyển giữa các version. Nếu sửa v1 sau đăng ký, digest tính lại sẽ khác digest lưu trong registry và CLI từ chối eval production. Cách phát hành đúng là tạo bundle mới. Registry hiện giữ đủ ba version và production trỏ về v2; digest của cả ba đã được đối chiếu lại với file bundle.

Ảnh lỗi priority thứ hai của baseline: [T003 — trả P3 dù nhãn đúng là P1](../../submission/evidence/cp2-v1-T003.png). Ảnh thể hiện đúng trace id `910c42f6df9929458337b20a7b859949` và `field_accuracy = 0,67`.

Ảnh [lọc version v1](../../submission/evidence/cp2-v1-version-filter.png) và [danh sách có T002/T003](../../submission/evidence/cp2-v1-version-filter-tickets.png) dùng truy vấn `isRootObservation:true version:v1-417e8368`, trả đúng 20 generation gốc. Bộ lọc chọn trực tiếp version, không chỉ loại trừ v2/v3, nên không lẫn bốn trace ADK không có version.

## 4. CP3 — Gate và bằng chứng

Gate kiểm tra đủ metric ở cả baseline và candidate, ít nhất 15 mẫu, coverage ít nhất 90%, đồng thời đòi hỏi latency và cost baseline dương để tính tỉ lệ. Thiếu bằng chứng được ưu tiên trả về INCONCLUSIVE. Khi đủ dữ liệu, gate tính đủ năm check, kể cả khi check đầu đã hỏng.

Thử giới hạn v1 còn 10 mẫu cho kết quả **INCONCLUSIVE**, dù JSON hợp lệ đạt 100%. Lý do là `n=10 < 15`; một kết quả đẹp trên tập nhỏ chưa đủ để phát hành. Lệnh và exit code 2 ở [traced-cp3-inconclusive.txt](../../submission/evidence/traced-cp3-inconclusive.txt).

Thử giữ nguyên v1 nhưng tăng temperature từ 0,2 lên 1,0 trong `scratch/v1-temp.yaml` làm score giảm từ **63,33% xuống 55%**. `score_drop=0,083333`, vượt mức tối đa `0,02`; bốn check còn lại vẫn đạt. Gate trả **FAIL**, exit code 1. Xem [traced-cp3-temperature-gate.txt](../../submission/evidence/traced-cp3-temperature-gate.txt).

INCONCLUSIVE nghĩa là chưa đủ căn cứ để kết luận; FAIL nghĩa là đủ căn cứ và đã thấy vi phạm policy. Cả hai đều chặn phát hành mặc định. So score với baseline giúp phát hiện chất lượng giảm dù output vẫn hợp lệ và chi phí không tăng. Một ngưỡng score tuyệt đối thấp có thể bỏ lọt loại regression này.

## 5. CP4 — Thiết kế v2 và phát hành

V2 giữ nguyên `logix-mini`, temperature 0,2, max_tokens 256 và schema `order_id`. Thay đổi tập trung vào prompt: định nghĩa P1/P2/P3, điều kiện chuyển cấp và một ví dụ JSON. Priority tăng từ **40% lên 85%**, đúng thêm 9 ticket; escalate tăng từ **60% lên 80%**, đúng thêm 4 ticket. Category giữ 90%.

| Metric | v1 | v2 | v3 hotfix |
|---|---|---|---|
| Score | 63.33% | 85.00% | 48.33% |
| Category | 90.00% | 90.00% | 60.00% |
| Priority | 40.00% | 85.00% | 35.00% |
| Escalate | 60.00% | 80.00% | 50.00% |
| JSON hợp lệ | 95.00% | 95.00% | 80.00% |
| Tool error | 0.00% | 0.00% | 0.00% |
| P95 latency (ms) | 1084.5 | 1126.9 | 1126.9 |
| Chi phí / ticket (USD) | 6.4e-05 | 8e-05 | 8e-05 |

V2 có digest `sha256:6e8fced92dc84253`. Độ trễ p95 tăng **42,4 ms**, tương đương **3,91%**, nhỏ hơn mức tăng cho phép 30%. Chi phí theo số đã làm tròn trong report tăng **25%**, nhỏ hơn giới hạn gấp đôi baseline. Prompt dài hơn làm tăng token đầu vào; mức tăng này đổi lại cải thiện rõ rệt ở priority và escalate. Đây là chi phí và latency giả lập của lab.

Lần release với `--judge-timeout 0.3` chỉ chấm được 12/20 ticket ở cả hai phía, coverage **60%**, nên action là **paused** và production vẫn ở v1. Lần tiếp theo đủ coverage, v2 qua cả năm check và được **promoted**. Bằng chứng nằm ở:

- [traced-cp4-paused.txt](../../submission/evidence/traced-cp4-paused.txt), release `rel-c2fe8e9b95`.
- [traced-cp4-promoted.txt](../../submission/evidence/traced-cp4-promoted.txt), release `rel-89cb9e644f`.
- [cp4-ci-pass.txt](../../submission/evidence/cp4-ci-pass.txt): lệnh CI cục bộ trả PASS, exit code 0.

Workflow `eval-gate.yml` đã có sẵn và được giữ nguyên. [PR v2 #1](https://github.com/minhh25/K5-Track2-DAY26-NguyenDinhMinh-2A202603867-LLMOps-AgentOps-Release-Observability/pull/1) từ `minhnd` vào `main` đã có check `eval-gate / gate` thành công trong 9 giây, commit `c52bde7`. [Ảnh check xanh](../../submission/evidence/cp4-pr1-green.png) đã được lưu. Đã có ảnh so sánh trace T002 giữa v1 và v2; đã bổ sung ảnh lỗi baseline T003 và hai lỗi hotfix T002/T011. Có thể mở cùng ticket T002 để so [v1](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/11eb9eb5609c8e5c7ec6a4cfafa95218) với [v2](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/1e11257c0c24244510fc8349d262684d). Log CI cục bộ chỉ chứng minh lệnh gate chạy thành công trên máy.

PR v2 #1 đã được merge ngày 12/12/2026 lúc 19:19:36 GMT+7. PR hotfix được tạo sau đó để kiểm tra chặn regression.

Ảnh đối chiếu cùng ticket T002: [v1 trả priority P3](../../submission/evidence/cp2-v1-T002.png), [v2 trả priority P2](../../submission/evidence/cp4-v2-T002.png). Input không đổi; `field_accuracy` tăng từ 0,67 lên 1,00, `json_valid` đều bằng 1. Hai ảnh có trace id khớp các link được dẫn ở trên.

## 6. CP5 — Báo cáo sự cố hotfix

### Diễn biến

Bảng dưới là lượt diễn tập được chạy lại sau khi cấu hình Langfuse; mọi report eval của lượt này có trace thật. Các dòng audit của lượt chạy offline ban đầu được giữ nguyên. Trước khi tái hiện, nhãn production được đưa về v1 bằng rollback với ticket `LAB-D26-TRACE`; sau năm bước dưới đây production trở lại v2. Giờ theo GMT+7 ngày 12/12/2026, lấy từ audit.

| Giờ | Hành động | Release id | Production sau xử lý |
|---|---|---|---|
| 19:33:20 | paused | `rel-c2fe8e9b95` | v1 |
| 19:33:26 | promoted | `rel-89cb9e644f` | v2 |
| 19:33:31 | blocked | `rel-c833ce3fe6` | v2 |
| 19:33:37 | override-promoted | `rel-a2e7b45c08` | v3 |
| 19:33:40 | rolled-back | `rel-7f5e7871ca` | v2 |

Hotfix do `make-fault` sinh có commit message “Tăng độ sáng tạo cho phần summary gửi khách”. [Diff](../../submission/evidence/cp5-diff.txt) cho thấy trường pinned duy nhất thay đổi là `params`: temperature tăng **0,2 → 1,3**, max_tokens vẫn 256. Digest hotfix là `sha256:ee763d7c11fdc711`.

### Nguyên nhân và tác động

Thay đổi temperature làm phân loại kém ổn định và tăng lỗi định dạng trong mock LLM. Score giảm **85% → 48,33%**, priority **85% → 35%**, category **90% → 60%**, escalate **80% → 50%**. JSON hợp lệ còn **80%**, tức 4/20 output không parse được. Ở v2 chỉ có 1/20 output không hợp lệ.

Hai output thể hiện lỗi mới, lấy từ [production-hotfix.json](../../submission/reports/production-hotfix.json):

- **T002:** v2 có `"priority": "P2"`; hotfix trả `"priority": P3"`, thiếu dấu mở ngoặc kép của giá trị nên JSON không hợp lệ.
- **T011:** v2 có JSON hợp lệ; hotfix trả đoạn `"priority": P2"`, cũng không parse được.

Trace hotfix: [T002](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/5c454d996d792cfa5e1224be8c555352), [T011](https://cloud.langfuse.com/project/cmxkcvy3q0clqad0k57ignz0j/traces/4cbcb79382db1f0de2c828666b356694). Lọc version `v3-ee763d7c` để mở generation output và score JSON của từng ticket. Các ảnh này thuộc lượt eval bổ sung đã gửi trace. Lượt phát hành được tái hiện tiếp với tracing bật; mỗi dòng audit liên kết trực tiếp đến report baseline/candidate/gate và trace id tương ứng.

Gate hỏng hai check: `json_valid_rate=0,8 < 0,95` và `score_drop=0,366667 > 0,02`. Latency và cost không đổi so với v2, tool error vẫn bằng 0. Vì vậy chỉ quan sát tài nguyên hoặc lỗi tool sẽ bỏ sót sự cố. [cp5-ci-fail.txt](../../submission/evidence/cp5-ci-fail.txt) có exit code 1; [traced-cp5-blocked.txt](../../submission/evidence/traced-cp5-blocked.txt) xác nhận production vẫn là v2 khi bị chặn.

Nếu policy chỉ giữ các ngưỡng tuyệt đối đang có thì **vẫn bắt được hotfix này**, vì JSON hợp lệ 80% thấp hơn 95%. Tuy nhiên check tương đối cho thấy thêm mức suy giảm chất lượng 36,67 điểm phần trăm. Với thử nghiệm temperature 1,0 ở CP3, JSON hợp lệ vẫn 95% và tool error bằng 0; chỉ hai ngưỡng tuyệt đối đó sẽ không phát hiện score giảm 8,33 điểm phần trăm.

Ảnh trên Langfuse: [hotfix T002](../../submission/evidence/cp5-hotfix-T002.png) và [hotfix T011](../../submission/evidence/cp5-hotfix-T011.png). Cả hai hiển thị cảnh báo JSON không hợp lệ, `json_valid = 0` và `field_accuracy = 0`. Output thiếu dấu ngoặc kép mở trước giá trị priority, trong khi `finish_reason=stop`; lỗi không đến từ output bị cắt do giới hạn token.

### Override và rollback

Override dùng tên `emergency-promotion-v1`, ticket **INC-D26-002**, lý do diễn tập phát hành khẩn cấp để đo ảnh hưởng và rollback ngay sau đánh giá. Gate vẫn ghi FAIL; action được ghi là `override-promoted`, không sửa thành PASS. Một lần eval production sau override tái hiện đúng score 48,33% và JSON hợp lệ 80%.

Trong vận hành thật, override cần người chịu trách nhiệm, người phê duyệt độc lập, ticket sự cố, giới hạn thời gian và điều kiện rollback. Nhánh override không nên biến thành đường đi mặc định khi deadline gấp.

Rollback dùng lệnh:

```bash
python src/run.py rollback --to-version 2 \
  --reason "Hotfix làm giảm chất lượng phân loại; khôi phục bundle v2 đã qua gate" \
  --ticket INC-D26-002
```

Thời gian chạy CLI rollback của lượt có cấu hình Langfuse là **0.426329 giây**, bao gồm khởi động Python và khởi tạo client. Số đo ở [traced-rollback-timing.txt](../../submission/evidence/traced-rollback-timing.txt); chưa bao gồm cơ chế cập nhật nhãn trên các worker của hệ thống thực tế. Lượt offline ban đầu mất 0,097260 giây và được giữ làm đối chiếu. Rollback chỉ dời nhãn về bundle đã đăng ký, không build lại hoặc chạy eval lại nên nhanh. Muốn áp dụng thực tế cần giữ đủ bundle cũ và bảo đảm các worker cập nhật nhãn theo cơ chế đã thống nhất.

Production cuối cùng là **v2**, digest `sha256:6e8fced92dc84253`. Năm hành động bắt buộc đều có trong [audit_log.jsonl](../../release/audit_log.jsonl). PR hotfix [#2](https://github.com/minhh25/K5-Track2-DAY26-NguyenDinhMinh-2A202603867-LLMOps-AgentOps-Release-Observability/pull/2) từ `minhnd-hotfix` vào `main` có check đỏ; [ảnh bằng chứng](../../submission/evidence/cp5-pr2-red.png) và [log gate trên GitHub](../../submission/evidence/cp5-github-gate-log.txt) đã được lưu. Workflow chạy 58 test đạt, 1 test ADK được bỏ qua vì CI chỉ cài thư viện lõi, rồi thất bại đúng ở bước eval gate với hai check JSON và score drop. PR vẫn mở, chưa merge.

Để phòng ngừa lặp lại, mọi thay đổi decoding phải đi qua review và gate; bật check bắt buộc trước merge, theo dõi JSON hợp lệ và score theo version, dùng canary trước khi mở toàn bộ traffic. Khi override, chuẩn bị sẵn version rollback và người trực theo dõi.

## 7. Bonus — Canary và drift

### B1 — Giữ bundle theo session

Router lưu cohort ngay lần gán đầu. Khi tăng tỉ lệ từ 5% lên 25%, 50% hoặc 100%, session đang mở giữ nguyên cohort; chỉ session mới dùng tỉ lệ mới. Hash ổn định vẫn chưa đủ nếu mỗi lượt lại so bucket với tỉ lệ hiện tại, vì một bucket 20 sẽ chuyển từ stable sang canary khi tăng 5% lên 25%.

Khi abort, router đưa tỉ lệ về 0, giữ assignment cũ và trả danh sách session canary đã sắp xếp để drain. Session mới đi stable, kể cả khi ai đó tăng tỉ lệ lại sau abort. Khi session kết thúc, assignment được giải phóng.

Hai test trong `tests/test_my_canary.py` kiểm tra tăng tỉ lệ qua nhiều mức, không đổi session cũ, gán session mới, abort, danh sách drain và mở lại session đã đóng. Cả hai đã đạt.

### B2 — Drift đầu vào

Lệnh drift cho **PSI = 0,3329**, mức **drift**. Tỉ lệ giao trễ tăng từ **40% lên 57,5%**, hàng hỏng giảm từ **20% xuống 5%**. Lưu ý: lệnh drift so bộ 20 ticket chính của học viên với **toàn bộ tập peak 40 ticket**; lệnh eval peak chọn riêng **20 ticket** theo MSSV. Hai phép đo không dùng cùng cỡ mẫu.

Bundle v2 không đổi nhưng eval peak `ds-7011325c3a` có score **88,33%**, so với **85%** ở tập chính. Category giảm **90% → 85%**, priority giữ **85%**, escalate tăng **80% → 95%**. Drift đầu vào không đồng nghĩa chất lượng chắc chắn giảm; phải xem kết quả theo nhóm và có nhãn đánh giá.

Có thể dùng mức dưới 0,1 là ổn định, 0,1–0,2 là theo dõi, trên 0,2 là điều tra. Để giảm báo động giả, nên đòi hỏi cửa sổ đủ mẫu, lệch kéo dài qua nhiều cửa sổ và so cùng mùa/khung giờ. Chỉ rollback khi có thêm bằng chứng chất lượng hoặc an toàn giảm; PSI đơn lẻ chưa đủ.

## 8. Khó khăn và cách xử lý

V1 liệt kê P1/P2/P3 nhưng chưa giải thích cách chọn, dẫn tới priority chỉ đúng 8/20 ticket. Bổ sung quy tắc ưu tiên và chuyển cấp giúp cải thiện đúng phần yếu mà không cần đổi model.

Judge timeout làm coverage còn 60% dù điểm trên phần đã chấm khá cao. Gate phải kiểm bằng chứng trước để tránh phát hành chỉ vì nhìn score đẹp.

Ban đầu chưa có key nên kiểm tra wiring ADK bằng model cục bộ. Sau khi điền key, Langfuse xác thực thành công và Gemini chạy hết bốn ví dụ. API đọc trace cũ trả lỗi 410 do đã được ngừng hỗ trợ; bước xác minh chuyển sang Observations API v2 và Scores API v3, xác nhận đủ 290 trace ticket cùng score phản hồi. Mã kiểm tra nằm ở `submission/check_langfuse.py`.

## 9. Tự đánh giá và kiểm tra lại

Phần digest, gate, release, bonus đã hoàn thiện. Bộ kiểm tra hiện có **59 test đạt**, gồm 9 test công khai và các test bổ sung cho thiếu metric, bằng ngưỡng, mẫu số tỉ lệ, override, canary, PSI và luồng ADK cục bộ. Test ẩn của lớp chưa được chạy nên chưa thể khẳng định điểm tự động cuối cùng.

`submission/verify_reports.py` chạy lại **28 report eval**, đối chiếu metric và từng ticket, kiểm tra gate của tám lần release và digest cả ba version; tất cả khớp. `submission/reproduce.py` chạy lại toàn bộ diễn tập trong thư mục tạm mới, không ghi đè registry hoặc bằng chứng hiện có.

Theo các mục C1–C6, phần code và luồng cục bộ đã có căn cứ kiểm tra; đã có ảnh bốn ví dụ ADK, hai lỗi baseline, so sánh v1/v2 và hai lỗi hotfix; có ảnh PR xanh và đỏ. Ảnh lọc version v1 đã hoàn tất. Còn đưa đầy đủ bằng chứng lên repo và nộp link LMS. Chưa tự nhận đủ điểm các mục cần bằng chứng dịch vụ. Hai phần bonus đã có code, test và số liệu; điểm chính thức vẫn cần bộ test ẩn và đánh giá của coach.

Điều rút ra rõ nhất là score tốt chưa đủ để phát hành: phải kiểm coverage, so với production hiện tại và ghi lại mọi quyết định. Nhờ giữ version bất biến và nhãn có thể di chuyển, việc quay lại bản ổn định trở nên đơn giản và kiểm tra được.

## 10. Tài liệu tham khảo

- `README.md`, `CHECKPOINTS.md`, `RUBRIC.md`, `SUBMISSION.md` của đề bài.
- Docstring trong `bundle.py`, `gate.py`, `release.py`, `canary.py`, `drift.py`.
- Mã nguồn Google ADK được cài trong môi trường để kiểm tra cách khai báo Workflow.
- Report và log chạy được liên kết trực tiếp trong các mục trên.
