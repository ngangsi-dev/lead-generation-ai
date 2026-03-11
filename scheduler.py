import asyncio
import schedule
import time
from datetime import datetime, timedelta
import os
import sys
from pathlib import Path
import json
import logging
from typing import Dict

# Add current directory to path for imports
sys.path.append(str(Path(__file__).parent))

from lead_generation_pipeline import LeadGenerationPipeline
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class LeadGenerationScheduler:
    """Handles automated scheduling of lead generation pipeline"""
    
    def __init__(self):
        self.pipeline = LeadGenerationPipeline()
        self.schedule_hour = int(os.getenv('SCHEDULE_HOUR', 2))
        self.schedule_minute = int(os.getenv('SCHEDULE_MINUTE', 0))
        self.timezone = os.getenv('TIMEZONE', 'America/Toronto')
        
        # Execution tracking
        self.last_execution = None
        self.execution_count = 0
        self.failed_executions = 0
        
    def run_pipeline_job(self):
        """Wrapper function to run the pipeline in the scheduler"""
        logger.info(f"🕐 Scheduled execution started at {datetime.now()}")
        
        try:
            # Run the pipeline
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            results = loop.run_until_complete(self.pipeline.run_full_pipeline())
            loop.close()
            
            self.execution_count += 1
            self.last_execution = datetime.now()
            
            if results['success']:
                logger.info(f"✅ Scheduled execution completed successfully")
                logger.info(f"📊 Results: {results['valid_leads']} leads extracted")
                self._send_success_notification(results)
            else:
                logger.error(f"❌ Scheduled execution failed: {results.get('error', 'Unknown error')}")
                self.failed_executions += 1
                self._send_failure_notification(results)
                
        except Exception as e:
            logger.error(f"❌ Critical error in scheduled execution: {e}")
            self.failed_executions += 1
            self._send_failure_notification({"error": str(e)})
    
    def _send_success_notification(self, results: Dict):
        """Sends success notification (placeholder for email/SMS integration)"""
        message = f"""
        ✅ Lead Generation Success!
        
        Execution Time: {results.get('end_time', 'Unknown')}
        Duration: {results.get('duration_minutes', 0):.1f} minutes
        Scraped Results: {results.get('scraped_results', 0)}
        Valid Leads: {results.get('valid_leads', 0)}
        CSV File: {results.get('csv_file', 'Not generated')}
        
        Total Executions: {self.execution_count}
        Failed Executions: {self.failed_executions}
        """
        
        logger.info("📧 Success notification would be sent here")
        # TODO: Implement email/SMS notification
        # self._send_notification(message, "success")
    
    def _send_failure_notification(self, results: Dict):
        """Sends failure notification (placeholder for email/SMS integration)"""
        message = f"""
        ❌ Lead Generation Failed!
        
        Error: {results.get('error', 'Unknown error')}
        Time: {datetime.now().isoformat()}
        
        Total Executions: {self.execution_count}
        Failed Executions: {self.failed_executions}
        
        Please check the logs for more details.
        """
        
        logger.error("📧 Failure notification would be sent here")
        # TODO: Implement email/SMS notification
        # self._send_notification(message, "failure")
    
    def get_status(self) -> Dict:
        """Returns current scheduler status"""
        return {
            "last_execution": self.last_execution.isoformat() if self.last_execution else None,
            "execution_count": self.execution_count,
            "failed_executions": self.failed_executions,
            "next_execution": self._get_next_execution_time(),
            "schedule": f"{self.schedule_hour:02d}:{self.schedule_minute:02d}",
            "timezone": self.timezone
        }
    
    def _get_next_execution_time(self) -> str:
        """Calculates next execution time"""
        now = datetime.now()
        next_run = now.replace(hour=self.schedule_hour, minute=self.schedule_minute, second=0, microsecond=0)
        
        # If the time has already passed today, schedule for tomorrow
        if next_run <= now:
            next_run += timedelta(days=1)
        
        return next_run.isoformat()
    
    def start_scheduler(self):
        """Starts the automated scheduler"""
        logger.info(f"🚀 Starting lead generation scheduler")
        logger.info(f"⏰ Scheduled to run daily at {self.schedule_hour:02d}:{self.schedule_minute:02d}")
        logger.info(f"🌍 Timezone: {self.timezone}")
        
        # Schedule the job
        schedule.every().day.at(f"{self.schedule_hour:02d}:{self.schedule_minute:02d}").do(self.run_pipeline_job)
        
        logger.info(f"⏳ Next execution: {self._get_next_execution_time()}")
        
        # Keep the scheduler running
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
                
                # Log status every hour
                if datetime.now().minute == 0:
                    status = self.get_status()
                    logger.info(f"📊 Scheduler Status - Executions: {status['execution_count']}, "
                              f"Failures: {status['failed_executions']}, "
                              f"Next: {status['next_execution']}")
                    
            except KeyboardInterrupt:
                logger.info("🛑 Scheduler stopped by user")
                break
            except Exception as e:
                logger.error(f"❌ Scheduler error: {e}")
                time.sleep(300)  # Wait 5 minutes before retrying
    
    def run_manual_execution(self):
        """Runs a manual execution outside of schedule"""
        logger.info("🔧 Running manual execution...")
        self.run_pipeline_job()
    
    def run_test_execution(self):
        """Runs a test execution with limited scope"""
        logger.info("🧪 Running test execution...")
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        results = loop.run_until_complete(self.pipeline.test_pipeline())
        loop.close()
        return results


def main():
    """Main function for scheduler"""
    scheduler = LeadGenerationScheduler()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "--test":
            logger.info("Running test execution...")
            results = scheduler.run_test_execution()
            print(f"Test completed. Success: {results['success']}")
            
        elif command == "--manual":
            logger.info("Running manual execution...")
            scheduler.run_manual_execution()
            
        elif command == "--status":
            status = scheduler.get_status()
            print(json.dumps(status, indent=2))
            
        elif command == "--help":
            print("""
Lead Generation Scheduler Commands:
--test      Run a test execution with limited scope
--manual    Run a manual execution immediately
--status    Show scheduler status
--help      Show this help message
(no args)   Start the automated scheduler
            """)
        else:
            print(f"Unknown command: {command}. Use --help for available commands.")
    else:
        # Start the automated scheduler
        scheduler.start_scheduler()


if __name__ == "__main__":
    main()
