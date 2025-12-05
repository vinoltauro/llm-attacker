import time
import statistics
import sys
import csv
import os
from datetime import datetime
from src.fast_attack import FastCaptchaAgent
from src.utils.logger import log

def run_benchmark(iterations=100):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_dir = "benchmark_results"
    os.makedirs(results_dir, exist_ok=True)
    results_file = os.path.join(results_dir, f"benchmark_{timestamp}.csv")
    
    log.info(f"STARTING BENCHMARK: {iterations} iterations")
    log.info(f"Saving detailed results to: {os.path.abspath(results_file)}")
    
    results = []
    times = []
    errors = 0
    
    # Initialize CSV
    with open(results_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(["Iteration", "Success", "Duration_Seconds", "Status", "Error_Message"])

    for i in range(iterations):
        log.info(f"--- Attack {i+1}/{iterations} ---")
        start_t = time.time()
        
        agent = FastCaptchaAgent()
        success = False
        error_msg = ""
        
        try:
            agent.start()
            success = agent.solve()
        except Exception as e:
            error_msg = str(e)
            log.error(f"Iteration {i+1} exception: {e}")
            errors += 1
        finally:
            agent.close()
            
        duration = time.time() - start_t
        results.append(success)
        times.append(duration)
        
        status = "PASSED" if success else "FAILED"
        log.info(f"Result {i+1}: {status} in {duration:.2f}s")
        
        with open(results_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([i+1, success, f"{duration:.4f}", status, error_msg])
        
        # --- QUOTA PROTECTION ---
        # Gemini Free Tier = 15 requests / min (1 request every 4 seconds)
        # Each attack uses ~8 requests. 
        # So we need to wait ~32 seconds between attacks to be safe.
        log.info("Sleeping 35s to respect Gemini API Quota...")
        time.sleep(35) 
        # ------------------------

    # Statistics
    total = len(results)
    wins = sum(results)
    losses = total - wins
    rate = (wins / total) * 100 if total > 0 else 0
    avg_time = statistics.mean(times) if times else 0
    
    print("\n\n")
    log.info("="*40)
    log.info("BENCHMARK FINAL REPORT")
    log.info("="*40)
    log.info(f"Total Attacks: {total}")
    log.info(f"Successful:    {wins}")
    log.info(f"Failed:        {losses}")
    log.info(f"Errors/Crash:  {errors}")
    log.info("-" * 20)
    log.info(f"SUCCESS RATE: {rate:.2f}%")
    log.info(f"Avg Duration: {avg_time:.2f}s")
    log.info("="*40)
    log.info(f"Detailed data saved to: {results_file}")

if __name__ == "__main__":
    count = 100
    if len(sys.argv) > 1:
        count = int(sys.argv[1])
        
    run_benchmark(count)