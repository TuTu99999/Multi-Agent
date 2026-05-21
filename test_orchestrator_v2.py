"""
Security Testing Orchestrator V2
===================================================
Điều phối 2 Agent (Osmedeus + ZAP) chạy trên OWASP Benchmark URL
Chỉ đo thời gian, thu thập kết quả thực tế - KHÔNG cần CSV ground truth
"""

import subprocess
import json
import time
import os
import sys
import re
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Tuple
import asyncio

from model_client import model_client


class SecurityOrchestratorAgent:
    """
    Agent điều phối chạy scan bằng Osmedeus + ZAP
    Quét trực tiếp trên OWASP Benchmark URL
    """
    
    def __init__(self, benchmark_url: str, output_dir: str = "benchmark_results"):
        """
        Args:
            benchmark_url: URL của OWASP Benchmark
            output_dir: Thư mục lưu kết quả
        """
        self.benchmark_url = benchmark_url
        self.output_dir = output_dir
        self.results = {
            "timestamp": datetime.now().isoformat(),
            "target_url": benchmark_url,
            "osmedeus": {},
            "zap": {},
            "metrics": {}
        }
        
        # Tạo output directory
        Path(self.output_dir).mkdir(parents=True, exist_ok=True)
    
    # =====================================================================
    # OSMEDEUS SCAN
    # =====================================================================
    
    async def run_osmedeus_scan(self) -> Tuple[float, Dict]:
        """
        Chạy Osmedeus scan với time measurement (async subprocess)
        """
        print(f"\n{'='*70}")
        print(f"🔍 OSMEDEUS SCAN")
        print(f"{'='*70}")
        print(f"Target: {self.benchmark_url}\n")
        
        start_time = time.time()
        
        try:
            # Lệnh Osmedeus - dùng module 'vuln-scan' để quét lỗ hổng
            cmd = [
                "osmedeus",
                "scan",
                "-t", self.benchmark_url,
            ]
            
            print(f"⏳ Chạy: {' '.join(cmd)}\n")
            
            # Dùng async subprocess
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=600
            )
            
            elapsed_time = time.time() - start_time
            
            result = {
                "status": "completed" if process.returncode == 0 else "error",
                "elapsed_time": elapsed_time,
                "stdout": stdout.decode(),
                "stderr": stderr.decode(),
                "return_code": process.returncode
            }
            
            print(f"✅ Osmedeus hoàn tất trong {elapsed_time:.2f} giây")
            
            # Thử đọc kết quả từ workspace
            hostname = self.benchmark_url.split("//")[1].split(":")[0]
            workspace_path = Path.home() / f"workspaces-osmedeus/{hostname}"
            
            if workspace_path.exists():
                print(f"📁 Workspace found: {workspace_path}")
                # Liệt kê file kết quả
                for root, dirs, files in os.walk(workspace_path):
                    for file in files:
                        if file.endswith('.json'):
                            file_path = Path(root) / file
                            try:
                                with open(file_path, 'r') as f:
                                    result["json"] = json.load(f)
                                print(f"📊 Found JSON: {file}")
                                break
                            except:
                                pass
            
            return elapsed_time, result
            
        except asyncio.TimeoutError:
            elapsed_time = time.time() - start_time
            print(f"⏱️  Osmedeus timeout sau {elapsed_time:.2f} giây")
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
        Chạy ZAP scan với time measurement (async subprocess)
        """
        print(f"\n{'='*70}")
        print(f"🔍 OWASP ZAP SCAN")
        print(f"{'='*70}")
        print(f"Target: {self.benchmark_url}\n")
        
        start_time = time.time()
        
        try:
            # ZAP cannot write to /opt/zaproxy/ (permission denied)
            # Use /tmp/ instead, then copy to output_dir
            zap_temp_json = "/tmp/zap_report.json"
            zap_output_json = os.path.join(self.output_dir, "zap_report.json")
            
            cmd = [
                "/opt/zaproxy/zap.sh",
                "-cmd",
                "-quickurl", self.benchmark_url,
                "-quickout", zap_temp_json
            ]
            
            print(f"⏳ Chạy: {' '.join(cmd)}\n")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=600
            )
            
            elapsed_time = time.time() - start_time
            
            result = {
                "status": "completed" if process.returncode == 0 else "error",
                "elapsed_time": elapsed_time,
                "stdout": stdout.decode(),
                "stderr": stderr.decode(),
                "return_code": process.returncode,
                "output_file": zap_output_json,
                "temp_file": zap_temp_json
            }
            
            print(f"✅ ZAP hoàn tất trong {elapsed_time:.2f} giây")
            
            # Copy ZAP result from /tmp to output_dir
            if os.path.exists(zap_temp_json):
                import shutil
                shutil.copy(zap_temp_json, zap_output_json)
                print(f"📋 Copied ZAP report to: {zap_output_json}")
            
            # Đọc kết quả JSON từ ZAP
            if os.path.exists(zap_output_json):
                try:
                    with open(zap_output_json, 'r') as f:
                        result["json"] = json.load(f)
                    print(f"📊 Đọc kết quả ZAP: {zap_output_json}")
                except Exception as e:
                    print(f"⚠️  Không thể đọc ZAP JSON: {e}")
            
            return elapsed_time, result
            
        except asyncio.TimeoutError:
            elapsed_time = time.time() - start_time
            print(f"⏱️  ZAP timeout sau {elapsed_time:.2f} giây")
            return elapsed_time, {"status": "timeout", "elapsed_time": elapsed_time}
        
        except Exception as e:
            elapsed_time = time.time() - start_time
            print(f"❌ Lỗi ZAP: {e}")
            return elapsed_time, {"status": "error", "error": str(e), "elapsed_time": elapsed_time}
    
    # =====================================================================
    # EXTRACT VULNERABILITIES
    # =====================================================================
    
    def extract_vulnerabilities(self, tool_result: Dict) -> List[Dict]:
        """
        Tách danh sách lỗ hổng từ kết quả scan
        """
        if "json" not in tool_result:
            return []
        
        json_data = tool_result["json"]
        
        # ZAP format
        if "alerts" in json_data:
            return json_data.get("alerts", [])
        
        # Osmedeus format
        if "vulnerabilities" in json_data:
            return json_data.get("vulnerabilities", [])
        
        return []
    
    # =====================================================================
    # GENERATE COMPARISON REPORT
    # =====================================================================
    
    async def generate_llm_report(self) -> str:
        """
        Dùng LLM để so sánh kết quả quét của 2 công cụ
        """
        print(f"\n{'='*70}")
        print(f"💡 GENERATING COMPARISON REPORT")
        print(f"{'='*70}\n")
        
        # Lấy dữ liệu
        osmedeus_time = self.results["osmedeus"].get("elapsed_time", 0)
        zap_time = self.results["zap"].get("elapsed_time", 0)
        
        osmedeus_vulns = self.extract_vulnerabilities(self.results["osmedeus"])
        zap_vulns = self.extract_vulnerabilities(self.results["zap"])
        
        metrics = self.results.get("metrics", {})
        
        # Tạo prompt chi tiết
        prompt = f"""Bạn là một chuyên gia phân tích bảo mật. Hãy so sánh kết quả scan của 2 công cụ bảo mật.

=== BENCHMARK TARGET ===
URL: {self.benchmark_url}
Scan Time: {datetime.now().isoformat()}

=== OSMEDEUS RESULTS ===
Response Time: {osmedeus_time:.2f} giây
Status: {self.results["osmedeus"].get("status", "unknown")}
Vulnerabilities Found: {len(osmedeus_vulns)}
Sample Details:
{json.dumps(osmedeus_vulns[:2], indent=2, default=str)[:500]}

=== OWASP ZAP RESULTS ===
Response Time: {zap_time:.2f} giây
Status: {self.results["zap"].get("status", "unknown")}
Vulnerabilities Found: {len(zap_vulns)}
Sample Details:
{json.dumps(zap_vulns[:2], indent=2, default=str)[:500]}

=== PERFORMANCE METRICS ===
Faster Tool: {metrics.get('faster_tool', 'N/A')}
Speed Ratio: {metrics.get('speed_ratio', 0):.2f}x
Time Difference: {metrics.get('time_difference', 0):.2f}s

=== REQUIREMENT ===
Vui lòng cung cấp báo cáo so sánh:

1. **EXECUTIVE SUMMARY** (2-3 câu tóm tắt)
   - Công cụ nào hoạt động tốt hơn?
   - Có lỗi gì xảy ra không?

2. **PERFORMANCE COMPARISON** (So sánh thời gian)
   - Công cụ nào nhanh hơn?
   - Tỷ lệ chênh lệch?

3. **VULNERABILITIES DETECTED** (Lỗ hổng phát hiện)
   - Osmedeus phát hiện bao nhiêu?
   - ZAP phát hiện bao nhiêu?
   - Có điểm nào giống nhau không?

4. **TOOL ASSESSMENT** (Đánh giá công cụ)
   - Osmedeus: Điểm mạnh, điểm yếu
   - ZAP: Điểm mạnh, điểm yếu

5. **RECOMMENDATIONS** (Khuyến nghị)
   - Khi nào dùng Osmedeus?
   - Khi nào dùng ZAP?
   - Có nên dùng cả 2 không?

Hãy trình bày rõ ràng, dùng ký hiệu markdown, dễ hiểu."""

        try:
            print("⏳ Gửi request đến LLM...\n")
            
            from autogen_agentchat.messages import UserMessage
            
            try:
                messages = [UserMessage(content=prompt, source="system")]
            except:
                messages = [{"role": "user", "content": prompt}]
            
            response = await model_client.create(messages)
            
            # Handle response
            if isinstance(response, dict):
                if 'content' in response:
                    report_content = response.get('content')
                elif 'choices' in response and len(response['choices']) > 0:
                    choice = response['choices'][0]
                    if isinstance(choice, dict) and 'message' in choice:
                        report_content = choice['message'].get('content', str(response))
                    else:
                        report_content = str(choice)
                else:
                    report_content = str(response)
            elif hasattr(response, 'content'):
                report_content = response.content
            else:
                report_content = str(response)
            
            print("✅ Nhận response từ LLM\n")
            return report_content
            
        except Exception as e:
            print(f"❌ Lỗi gọi LLM: {e}")
            print("⏳ Tạo báo cáo fallback...")
            return self._generate_basic_report(osmedeus_vulns, zap_vulns, osmedeus_time, zap_time, metrics)
    
    def _generate_basic_report(self, osmedeus_vulns: List[Dict], zap_vulns: List[Dict], osmedeus_time: float, zap_time: float, metrics: Dict) -> str:
        """
        Tạo báo cáo cơ bản khi LLM không khả dụng
        """
        faster_tool = metrics.get('faster_tool', 'N/A')
        speed_ratio = metrics.get('speed_ratio', 0)
        osmedeus_count = len(osmedeus_vulns)
        zap_count = len(zap_vulns)
        
        report = f"""# 🔒 Security Testing Orchestrator Report

## Executive Summary

Báo cáo so sánh **Osmedeus** và **OWASP ZAP** trên OWASP Benchmark:

- **Osmedeus**: Hoàn thành trong {osmedeus_time:.2f}s, phát hiện {osmedeus_count} lỗ hổng
- **ZAP**: Hoàn thành trong {zap_time:.2f}s, phát hiện {zap_count} lỗ hổng
- **Công cụ nhanh hơn**: {faster_tool.upper()} ({speed_ratio:.2f}x lần)

## Performance Comparison

| Metric | Osmedeus | ZAP |
|--------|----------|-----|
| Response Time | {osmedeus_time:.2f}s | {zap_time:.2f}s |
| Vulnerabilities Found | {osmedeus_count} | {zap_count} |
| Faster Tool | {'✅' if faster_tool.lower() == 'osmedeus' else '❌'} | {'✅' if faster_tool.lower() == 'zap' else '❌'} |
| Speed Advantage | {speed_ratio:.2f}x | 1x |

## Vulnerabilities Detected

- **Osmedeus**: {osmedeus_count} lỗ hổng
- **ZAP**: {zap_count} lỗ hổng
- **Total**: {osmedeus_count + zap_count} lỗ hổng

## Tool Assessment

### Osmedeus
- ✅ **Strengths**:
  - Quét cực nhanh ({osmedeus_time:.2f}s)
  - Lightweight, dễ sử dụng
  - Tốt cho security reconnaissance nhanh
  
- ❌ **Weaknesses**:
  - Phát hiện ít lỗ hổng hơn ({osmedeus_count} vs {zap_count})
  - Cần cấu hình bổ sung cho deep scanning

### OWASP ZAP
- ✅ **Strengths**:
  - Phát hiện chi tiết hơn ({zap_count} lỗ hổng)
  - Hỗ trợ authenticated scanning
  - GUI và API rất tốt
  
- ❌ **Weaknesses**:
  - Chậm hơn ({speed_ratio:.2f}x)
  - Tiêu tốn nhiều memory

## Recommendations

### Khi nào dùng Osmedeus?
- Cần reconnaissance nhanh chóng
- Scanning nhiều targets trong thời gian ngắn
- Kiểm tra ban đầu (initial scanning)

### Khi nào dùng ZAP?
- Cần phát hiện chi tiết vulnerabilities
- Ưu tiên độ kỹ lưỡng hơn tốc độ
- Scanning ứng dụng web production

### Dùng cả 2?
✅ **Khuyến nghị**: Sử dụng cả 2 công cụ để có hiệu quả tối ưu:
1. Sử dụng **Osmedeus** để quét nhanh
2. Sử dụng **ZAP** để deep scan các vùng nguy hiểm

## Conclusion

Cả **Osmedeus** và **ZAP** đều là công cụ quét bảo mật tuyệt vời, phục vụ mục đích khác nhau:

- **Osmedeus**: Tối ưu cho tốc độ ({osmedeus_time:.2f}s)
- **ZAP**: Tối ưu cho độ chi tiết ({zap_count} lỗ hổng)

**Khuyến nghị cuối cùng**: Kết hợp cả 2 công cụ trong quy trình security testing để đạt hiệu quả tối ưu.

---
*Report generated by Security Testing Orchestrator v2*
*Target: {self.benchmark_url}*
*Generated: {datetime.now().isoformat()}*
"""
        return report
    
    # =====================================================================
    # SAVE RESULTS
    # =====================================================================
    
    def _save_results(self, llm_report: str):
        """
        Lưu kết quả scan ra file
        """
        # Lưu JSON
        json_file = os.path.join(self.output_dir, f"orchestration_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
        with open(json_file, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"✅ Results saved: {json_file}")
        
        # Lưu Markdown report
        md_file = os.path.join(self.output_dir, f"llm_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md")
        with open(md_file, 'w') as f:
            f.write("# Security Testing Report\n\n")
            f.write(f"Generated: {datetime.now().isoformat()}\n\n")
            f.write(llm_report)
        print(f"✅ LLM Report saved: {md_file}")
    
    def _print_summary(self, llm_report: str):
        """
        In tóm tắt báo cáo
        """
        print(f"\n{'#'*70}")
        print(f"# 📊 FINAL REPORT")
        print(f"{'#'*70}\n")
        print(llm_report[:1000] + "...\n")
    
    # =====================================================================
    # MAIN ORCHESTRATION
    # =====================================================================
    
    async def run_orchestration(self):
        """
        Chạy toàn bộ quy trình orchestration
        """
        print(f"\n{'#'*70}")
        print(f"# SECURITY TESTING ORCHESTRATOR V2")
        print(f"# Osmedeus + ZAP on OWASP Benchmark (Direct URL - No CSV)")
        print(f"# Target: {self.benchmark_url}")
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
        
        # 2. Generate metrics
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
        print(f"  Osmedeus: {osmedeus_time:.2f}s")
        print(f"  ZAP: {zap_time:.2f}s")
        print(f"  Faster: {metrics['faster_tool']} ({metrics['speed_ratio']:.2f}x)")
        
        # 3. Generate LLM report
        llm_report = await self.generate_llm_report()
        
        # 4. Save results
        self._save_results(llm_report)
        
        # 5. Print summary
        self._print_summary(llm_report)


async def main():
    """
    Main entry point
    """
    # Configuration
    benchmark_url = "https://localhost:8443/benchmark/"
    output_dir = "benchmark_results"
    
    # Create orchestrator
    orchestrator = SecurityOrchestratorAgent(
        benchmark_url=benchmark_url,
        output_dir=output_dir
    )
    
    # Run orchestration
    try:
        await orchestrator.run_orchestration()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
 thấy code ổn với link này ko