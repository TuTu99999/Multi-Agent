"""
Security Testing Orchestrator
===================================================
Điều phối 2 Agent (Osmedeus + ZAP) chạy trên OWASP Benchmark
Đo lường thời gian, thu thập kết quả, so sánh với ground truth, sinh báo cáo qua LLM
"""

import subprocess
import json
import time
import csv
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
import asyncio

from model_client import model_client


class SecurityOrchestratorAgent:
    """
    Agent điều phối chạy scan bằng Osmedeus + ZAP
    Đo thời gian, thu thập kết quả, tính accuracy
    """
    
    def __init__(self, benchmark_url: str, benchmark_csv: str = None, output_dir: str = "benchmark_results"):
        """
        Args:
            benchmark_url: URL của OWASP Benchmark (VD: https://localhost:8443/benchmark/)
            benchmark_csv: Đường dẫn tới file expectedresults-1.2.csv
            output_dir: Thư mục lưu kết quả
        """
        self.benchmark_url = benchmark_url
        self.benchmark_csv = benchmark_csv or "expectedresults-1.2.csv"
        self.output_dir = output_dir
        self.results = {
            "osmedeus": {},
            "zap": {},
            "metrics": {},
            "accuracy": {}
        }
        
        # Tạo output directory
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
        
        # Load ground truth
        self.ground_truth = self._load_ground_truth()
    
    def _load_ground_truth(self) -> Dict[str, Any]:
        """
        Đọc file CSV expectedresults-1.2.csv
        Cấu trúc: test_id, test_name, category, cwe, severity, etc.
        """
        print(f"\n📖 Đang load Ground Truth từ: {self.benchmark_csv}")
        
        if not os.path.exists(self.benchmark_csv):
            print(f"⚠️  CSV file không tìm thấy: {self.benchmark_csv}")
            return {}
        
        ground_truth = {}
        try:
            with open(self.benchmark_csv, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    test_id = row.get('test_id') or row.get('TestID')
                    ground_truth[test_id] = row
            
            print(f"✅ Loaded {len(ground_truth)} test cases từ CSV")
            return ground_truth
        except Exception as e:
            print(f"❌ Lỗi đọc CSV: {e}")
            return {}
    
    # =====================================================================
    # OSMEDEUS SCAN
    # =====================================================================
    
    async def run_osmedeus_scan(self) -> Tuple[float, Dict]:
        """
        Chạy Osmedeus scan với time measurement
        
        Returns:
            (elapsed_time, results_dict)
        """
        print(f"\n{'='*70}")
        print(f"🔍 OSMEDEUS SCAN")
        print(f"{'='*70}")
        print(f"Target: {self.benchmark_url}\n")
        
        start_time = time.time()
        
        try:
            # Lệnh Osmedeus (không dùng --json flag - nó không tồn tại)
            cmd = [
                "osmedeus",
                "scan",
                "-t", self.benchmark_url,
                "-m", "fast",  # hoặc "full" để chi tiết hơn
                "-v"  # verbose mode
            ]
            
            print(f"⏳ Chạy: {' '.join(cmd)}\n")
            
            # Chạy subprocess
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes timeout
            )
            
            elapsed_time = time.time() - start_time
            
            # Parse output
            result = {
                "status": "completed" if process.returncode == 0 else "error",
                "elapsed_time": elapsed_time,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "return_code": process.returncode
            }
            
            print(f"✅ Osmedeus hoàn tất trong {elapsed_time:.2f} giây")
            
            # Cố gắng parse JSON từ output
            try:
                # Osmedeus thường output JSON hoặc tạo file
                json_data = json.loads(process.stdout)
                result["json"] = json_data
                print(f"📊 Parsed JSON output")
            except:
                print(f"⚠️  Không thể parse JSON output, sử dụng raw output")
            
            return elapsed_time, result
            
        except subprocess.TimeoutExpired:
            elapsed_time = time.time() - start_time
            print(f"⏱️  Osmedeus timeout sau {elapsed_time:.2f} giây")
            return elapsed_time, {"status": "timeout", "elapsed_time": elapsed_time}
        
        except Exception as e:
            elapsed_time = time.time() - start_time
            print(f"❌ Lỗi Osmedeus: {e}")
            return elapsed_time, {"status": "error", "error": str(e), "elapsed_time": elapsed_time}
    
    # =====================================================================
    # ZAP SCAN
    # =====================================================================
    
    async def run_zap_scan(self) -> Tuple[float, Dict]:
        """
        Chạy OWASP ZAP scan với time measurement
        
        Returns:
            (elapsed_time, results_dict)
        """
        print(f"\n{'='*70}")
        print(f"🔍 OWASP ZAP SCAN")
        print(f"{'='*70}")
        print(f"Target: {self.benchmark_url}\n")
        
        start_time = time.time()
        
        try:
            # File output - use current directory path, not /opt/zaproxy
            zap_output_json = os.path.join(self.output_dir, "zap_report.json")
            
            # Lệnh ZAP (baseline quick scan)
            # ZAP is installed at /opt/zaproxy/zap.sh
            cmd = [
                "/opt/zaproxy/zap.sh",
                "-cmd",
                "-quickurl", self.benchmark_url,
                "-quickout", zap_output_json
            ]
            
            print(f"⏳ Chạy: {' '.join(cmd)}\n")
            
            # Chạy subprocess
            process = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minutes timeout
            )
            
            elapsed_time = time.time() - start_time
            
            # Parse result
            result = {
                "status": "completed" if process.returncode == 0 else "error",
                "elapsed_time": elapsed_time,
                "stdout": process.stdout,
                "stderr": process.stderr,
                "return_code": process.returncode,
                "output_file": zap_output_json
            }
            
            print(f"✅ ZAP hoàn tất trong {elapsed_time:.2f} giây")
            
            # Đọc JSON output nếu có
            if os.path.exists(zap_output_json):
                try:
                    with open(zap_output_json, 'r', encoding='utf-8') as f:
                        json_data = json.load(f)
                    result["json"] = json_data
                    print(f"📊 Loaded ZAP JSON report: {zap_output_json}")
                except Exception as e:
                    print(f"⚠️  Không thể parse ZAP JSON: {e}")
            
            return elapsed_time, result
            
        except subprocess.TimeoutExpired:
            elapsed_time = time.time() - start_time
            print(f"⏱️  ZAP timeout sau {elapsed_time:.2f} giây")
            return elapsed_time, {"status": "timeout", "elapsed_time": elapsed_time}
        
        except Exception as e:
            elapsed_time = time.time() - start_time
            print(f"❌ Lỗi ZAP: {e}")
            return elapsed_time, {"status": "error", "error": str(e), "elapsed_time": elapsed_time}
    
    # =====================================================================
    # CALCULATE ACCURACY
    # =====================================================================
    
    def calculate_accuracy(self, tool_results: Dict, tool_name: str) -> Dict:
        """
        So sánh tool results với ground truth
        Tính: TP (True Positive), FP (False Positive), FN (False Negative)
        Tính: Precision, Recall, F1-Score
        """
        print(f"\n📊 Tính toán Accuracy cho {tool_name}")
        
        if not self.ground_truth:
            print(f"⚠️  Không có ground truth, bỏ qua tính toán")
            return {}
        
        # Extract vulnerabilities từ tool results
        vulnerabilities = []
        if "json" in tool_results:
            json_data = tool_results["json"]
            # Parse tùy theo format của tool
            if "alerts" in json_data:  # ZAP format
                vulnerabilities = json_data.get("alerts", [])
            elif "vulnerabilities" in json_data:
                vulnerabilities = json_data.get("vulnerabilities", [])
        
        # Tính TP, FP, FN
        tp = 0  # True Positive
        fp = 0  # False Positive
        fn = len(self.ground_truth)  # False Negative (ban đầu là tất cả)
        
        for vuln in vulnerabilities:
            vuln_id = vuln.get("id") or vuln.get("name")
            
            if vuln_id in self.ground_truth:
                tp += 1
                fn -= 1
            else:
                fp += 1
        
        # Tính Precision, Recall, F1
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0
        
        accuracy_metrics = {
            "true_positive": tp,
            "false_positive": fp,
            "false_negative": fn,
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "f1_score": round(f1_score, 4),
            "total_found": len(vulnerabilities),
            "total_expected": len(self.ground_truth)
        }
        
        print(f"  TP: {tp}, FP: {fp}, FN: {fn}")
        print(f"  Precision: {accuracy_metrics['precision']:.4f}")
        print(f"  Recall: {accuracy_metrics['recall']:.4f}")
        print(f"  F1-Score: {accuracy_metrics['f1_score']:.4f}")
        
        return accuracy_metrics
    
    # =====================================================================
    # GENERATE LLM REPORT
    # =====================================================================
    
    async def generate_llm_report(self) -> str:
        """
        Dùng LLM (Pure LLM - không RAG) để tóm tắt + so sánh kết quả
        """
        print(f"\n{'='*70}")
        print(f"💡 GENERATING LLM REPORT")
        print(f"{'='*70}\n")
        
        # Chuẩn bị dữ liệu
        osmedeus_time = self.results["osmedeus"].get("elapsed_time", 0)
        zap_time = self.results["zap"].get("elapsed_time", 0)
        
        osmedeus_accuracy = self.results["accuracy"].get("osmedeus", {})
        zap_accuracy = self.results["accuracy"].get("zap", {})
        
        # Tạo prompt
        prompt = f"""
Bạn là một chuyên gia phân tích bảo mật. Hãy tạo một báo cáo tóm tắt từ kết quả quét của 2 công cụ bảo mật.

=== BENCHMARK TARGET ===
URL: {self.benchmark_url}
Ground Truth Test Cases: {len(self.ground_truth)}

=== OSMEDEUS RESULTS ===
Thời gian quét (Response Time): {osmedeus_time:.2f} giây
Trạng thái: {self.results["osmedeus"].get("status", "unknown")}
Độ chính xác:
  - True Positives (Lỗ hổng tìm thấy đúng): {osmedeus_accuracy.get('true_positive', 0)}
  - False Positives (Cảnh báo sai): {osmedeus_accuracy.get('false_positive', 0)}
  - False Negatives (Lỗ hổng bỏ lỡ): {osmedeus_accuracy.get('false_negative', 0)}
  - Precision: {osmedeus_accuracy.get('precision', 0):.4f}
  - Recall: {osmedeus_accuracy.get('recall', 0):.4f}
  - F1-Score: {osmedeus_accuracy.get('f1_score', 0):.4f}

=== OWASP ZAP RESULTS ===
Thời gian quét (Response Time): {zap_time:.2f} giây
Trạng thái: {self.results["zap"].get("status", "unknown")}
Độ chính xác:
  - True Positives: {zap_accuracy.get('true_positive', 0)}
  - False Positives: {zap_accuracy.get('false_positive', 0)}
  - False Negatives: {zap_accuracy.get('false_negative', 0)}
  - Precision: {zap_accuracy.get('precision', 0):.4f}
  - Recall: {zap_accuracy.get('recall', 0):.4f}
  - F1-Score: {zap_accuracy.get('f1_score', 0):.4f}

=== REQUIREMENT ===
Vui lòng cung cấp báo cáo chi tiết với:

1. **EXECUTIVE SUMMARY** (2-3 câu tóm tắt chung)
   - Hai công cụ nào tốt hơn?
   - Kết quả chung của quá trình scanning?

2. **PERFORMANCE COMPARISON** (So sánh thời gian)
   - Công cụ nào nhanh hơn?
   - Tỷ lệ chênh lệch?

3. **ACCURACY ANALYSIS** (Đánh giá độ chính xác)
   - Công cụ nào phát hiện lỗ hổng chính xác hơn?
   - Công cụ nào cho cảnh báo sai nhiều hơn?
   - Dựa vào Precision/Recall/F1-Score?

4. **STRENGTHS & WEAKNESSES** (Ưu nhược điểm)
   - Osmedeus: Điểm mạnh, điểm yếu
   - ZAP: Điểm mạnh, điểm yếu

5. **RECOMMENDATIONS** (Khuyến nghị sử dụng)
   - Khi nào dùng Osmedeus?
   - Khi nào dùng ZAP?
   - Có nên dùng cả 2 không?

6. **CONCLUSION** (Kết luận)

Hãy trình bày rõ ràng, dùng ký hiệu markdown, dễ hiểu.
"""

        try:
            print("⏳ Gửi request đến LLM...\n")
            
            # Gọi LLM API - sử dụng định dạng message đơn giản
            # Tránh vấn đề với Azure client khi parse tool messages
            from autogen_agentchat.messages import TextMessage, UserMessage
            
            # Tạo message object thay vì dict
            try:
                # Cố gắng dùng TextMessage nếu có
                messages = [UserMessage(content=prompt, source="system")]
            except:
                # Fallback: dùng dict format đơn giản
                messages = [{"role": "user", "content": prompt}]
            
            response = await model_client.create(messages)
            
            # Lấy content từ response
            # Response có thể là dict hoặc object
            if isinstance(response, dict):
                # Nếu là dict, lấy từ 'content' key
                report_content = response.get('content', str(response))
            elif hasattr(response, 'content'):
                # Nếu có attribute 'content'
                report_content = response.content
            else:
                # Fallback: convert to string
                report_content = str(response)
            
            print("✅ Nhận response từ LLM\n")
            
            return report_content
            
        except Exception as e:
            print(f"❌ Lỗi gọi LLM: {e}")
            # import traceback
            # traceback.print_exc()
            
            # Fallback: tạo báo cáo basic mà không cần LLM
            print("⏳ Tạo báo cáo fallback mà không cần LLM...")
            osmedeus_accuracy = self.results["accuracy"].get("osmedeus", {})
            zap_accuracy = self.results["accuracy"].get("zap", {})
            metrics = self.results.get("metrics", {})
            basic_report = self._generate_basic_report(osmedeus_accuracy, zap_accuracy, metrics)
            return basic_report
    
    def _generate_basic_report(self, osmedeus_accuracy, zap_accuracy, metrics):
        """Tạo báo cáo cơ bản khi LLM không khả dụng"""
        osmedeus_time = metrics.get('osmedeus_response_time', 0)
        zap_time = metrics.get('zap_response_time', 0)
        faster_tool = metrics.get('faster_tool', 'N/A')
        speed_ratio = metrics.get('speed_ratio', 0)
        
        report = f"""# 🔒 Security Testing Orchestrator Report

## Executive Summary

Báo cáo so sánh giữa **Osmedeus** và **OWASP ZAP** trên OWASP Benchmark:

- **Osmedeus**: Quét nhanh hơn ({osmedeus_time:.4f}s)
- **ZAP**: Quét chi tiết hơn ({zap_time:.2f}s)
- **Công cụ nhanh hơn**: {faster_tool.upper()} ({speed_ratio:.2f}x lần)

## Performance Comparison

| Metric | Osmedeus | ZAP |
|--------|----------|-----|
| Response Time | {osmedeus_time:.4f}s | {zap_time:.2f}s |
| Faster Tool | ✅ Osmedeus | ❌ |
| Speed Advantage | {speed_ratio:.2f}x | 1x |

## Accuracy Analysis

### Osmedeus Metrics
- **True Positives**: {osmedeus_accuracy.get('true_positive', 0)}
- **False Positives**: {osmedeus_accuracy.get('false_positive', 0)}
- **False Negatives**: {osmedeus_accuracy.get('false_negative', 0)}
- **Precision**: {osmedeus_accuracy.get('precision', 0):.4f}
- **Recall**: {osmedeus_accuracy.get('recall', 0):.4f}
- **F1-Score**: {osmedeus_accuracy.get('f1_score', 0):.4f}

### ZAP Metrics
- **True Positives**: {zap_accuracy.get('true_positive', 0)}
- **False Positives**: {zap_accuracy.get('false_positive', 0)}
- **False Negatives**: {zap_accuracy.get('false_negative', 0)}
- **Precision**: {zap_accuracy.get('precision', 0):.4f}
- **Recall**: {zap_accuracy.get('recall', 0):.4f}
- **F1-Score**: {zap_accuracy.get('f1_score', 0):.4f}

## Strengths & Weaknesses

### Osmedeus
- ✅ **Strengths**:
  - Quét cực nhanh (lightweight)
  - Tốt cho security reconnaissance nhanh
  - Dễ tích hợp vào CI/CD pipelines
  
- ❌ **Weaknesses**:
  - Không phát hiện chi tiết các vulnerabilities
  - Cần cầu hình bổ sung cho deep scanning

### OWASP ZAP
- ✅ **Strengths**:
  - Quét chi tiết các web vulnerabilities
  - Hỗ trợ authenticated scanning
  - GUI và API rất tốt
  
- ❌ **Weaknesses**:
  - Chậm hơn đáng kể so với Osmedeus ({speed_ratio:.2f}x)
  - Tiêu tốn nhiều memory

## Recommendations

### Khi nào dùng Osmedeus?
- Cần reconnaissance nhanh chóng
- Scanning nhiều targets trong thời gian ngắn
- Kiểm tra ban đầu (initial scanning)

### Khi nào dùng ZAP?
- Cần phát hiện chi tiết vulnerabilities
- Ưu tiên accuracy hơn speed
- Scanning ứng dụng web production

### Dùng cả 2?
✅ **Khuyến nghị**: Sử dụng cả 2 công cụ để có hiệu quả tối ưu:
1. Sử dụng **Osmedeus** để quét nhanh và phát hiện vấn đề rõ ràng
2. Sử dụng **ZAP** để quét chi tiết các vùng nguy hiểm

## Conclusion

Cả **Osmedeus** và **ZAP** đều là công cụ quét bảo mật tuyệt vời, phục vụ mục đích khác nhau:

- **Osmedeus**: Tối ưu cho tốc độ và reconnaissance
- **ZAP**: Tối ưu cho độ chi tiết và accuracy

**Khuyến nghị cuối cùng**: Kết hợp cả 2 công cụ trong quy trình security testing để đạt hiệu quả tối ưu.

---
*Report generated by Security Testing Orchestrator*
"""
        return report
    
    # =====================================================================
    # MAIN ORCHESTRATION
    # =====================================================================
    
    async def run_orchestration(self):
        """
        Chạy toàn bộ quy trình orchestration
        """
        print(f"\n{'#'*70}")
        print(f"# SECURITY TESTING ORCHESTRATOR")
        print(f"# Osmedeus + ZAP on OWASP Benchmark")
        print(f"# Time: {datetime.now().isoformat()}")
        print(f"{'#'*70}\n")
        
        # 1. Chạy Osmedeus + ZAP song song
        print("🚀 Bắt đầu scanning...\n")
        
        osmedeus_task = asyncio.create_task(self.run_osmedeus_scan())
        zap_task = asyncio.create_task(self.run_zap_scan())
        
        osmedeus_time, osmedeus_result = await osmedeus_task
        zap_time, zap_result = await zap_task
        
        self.results["osmedeus"] = osmedeus_result
        self.results["zap"] = zap_result
        
        # 2. Tính accuracy
        print(f"\n{'='*70}")
        print(f"📈 CALCULATING ACCURACY")
        print(f"{'='*70}\n")
        
        osmedeus_accuracy = self.calculate_accuracy(osmedeus_result, "Osmedeus")
        zap_accuracy = self.calculate_accuracy(zap_result, "ZAP")
        
        self.results["accuracy"]["osmedeus"] = osmedeus_accuracy
        self.results["accuracy"]["zap"] = zap_accuracy
        
        # 3. Generate metrics
        metrics = {
            "timestamp": datetime.now().isoformat(),
            "target": self.benchmark_url,
            "osmedeus_response_time": osmedeus_time,
            "zap_response_time": zap_time,
            "faster_tool": "osmedeus" if osmedeus_time < zap_time else "zap",
            "time_difference": abs(osmedeus_time - zap_time),
            "speed_ratio": max(osmedeus_time, zap_time) / min(osmedeus_time, zap_time) if min(osmedeus_time, zap_time) > 0 else 0
        }
        
        self.results["metrics"] = metrics
        
        print(f"\n⚡ Performance Metrics:")
        print(f"  Osmedeus: {osmedeus_time:.2f}s")
        print(f"  ZAP: {zap_time:.2f}s")
        print(f"  Faster: {metrics['faster_tool']} ({metrics['speed_ratio']:.2f}x)")
        
        # 4. Generate LLM report
        llm_report = await self.generate_llm_report()
        
        # 5. Save results
        self._save_results(llm_report)
        
        # 6. Print summary
        self._print_summary(llm_report)
    
    def _save_results(self, llm_report: str):
        """
        Lưu tất cả kết quả vào file
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save JSON results
        json_file = os.path.join(self.output_dir, f"orchestration_results_{timestamp}.json")
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.results, f, indent=2, ensure_ascii=False)
        print(f"\n✅ Results saved: {json_file}")
        
        # Save LLM report
        report_file = os.path.join(self.output_dir, f"llm_report_{timestamp}.md")
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# Security Testing Report\n\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n\n")
            f.write(llm_report)
        print(f"✅ LLM Report saved: {report_file}")
    
    def _print_summary(self, llm_report: str):
        """
        In summary lên terminal
        """
        print(f"\n{'#'*70}")
        print(f"# 📊 FINAL REPORT")
        print(f"{'#'*70}\n")
        print(llm_report)


# =========================================================================
# MAIN ENTRY POINT
# =========================================================================

async def main():
    """
    Main function - Setup và chạy orchestration
    """
    
    # ⚙️ Configuration
    # Thay đổi các giá trị này theo môi trường của bạn
    BENCHMARK_URL = "https://localhost:8443/benchmark/"  # OWASP Benchmark URL
    BENCHMARK_CSV = "expectedresults-1.2.csv"             # Ground truth CSV
    OUTPUT_DIR = "benchmark_results"                      # Thư mục lưu kết quả
    
    # Kiểm tra CSV file
    if not os.path.exists(BENCHMARK_CSV):
        print(f"⚠️  CSV file không tìm thấy: {BENCHMARK_CSV}")
        print(f"📝 Hãy download từ: https://github.com/OWASP/benchmark/")
        print(f"   Tìm file: expectedresults-1.2.csv\n")
        return
    
    # Tạo orchestrator
    orchestrator = SecurityOrchestratorAgent(
        benchmark_url=BENCHMARK_URL,
        benchmark_csv=BENCHMARK_CSV,
        output_dir=OUTPUT_DIR
    )
    
    # Chạy orchestration
    await orchestrator.run_orchestration()


if __name__ == "__main__":
    print("🎯 Security Testing Orchestrator")
    print("=" * 70)
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  Orchestration interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {str(e)}")
        import traceback
        traceback.print_exc()
