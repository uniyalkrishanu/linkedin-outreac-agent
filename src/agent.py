"""
LinkedIn Outreach Agent - Main Orchestration Module

Coordinates the entire workflow from data collection to message generation
"""

import logging
import json
import csv
import time
from pathlib import Path
from typing import Dict, List, Any, Optional

from utils import (
    load_config, 
    save_json, 
    load_json,
    RateLimiter,
    create_output_filename,
    sanitize_for_csv,
    format_timestamp
)
from data_collector import LinkedInDataCollector
from profile_analyzer import ProfileAnalyzer
from message_generator import MessageGenerator

logger = logging.getLogger(__name__)


class LinkedInOutreachAgent:
    """
    Main orchestration agent for LinkedIn outreach workflow
    """
    
    def __init__(self, config_path: str = "config/config.yaml"):
        """Initialize the agent with configuration"""
        
        logger.info("Initializing LinkedIn Outreach Agent")
        
        # Load config
        self.config = load_config(config_path)
        
        # Initialize components
        self.data_collector = LinkedInDataCollector(self.config)
        self.analyzer = ProfileAnalyzer(self.config)
        self.message_generator = MessageGenerator(self.config)
        
        # Rate limiter
        max_rpm = self.config.get('rate_limiting', {}).get('max_requests_per_minute', 10)
        self.rate_limiter = RateLimiter(max_rpm)
        
        # Output directory
        self.output_dir = Path("data/outputs")
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info("Agent initialized successfully")
    
    def process_profile(
        self,
        name: str,
        linkedin_url: str = None,
        profile_data: str = None,
        custom_context: str = ""
    ) -> Dict[str, Any]:
        """
        Process a single LinkedIn profile through the entire workflow
        
        Args:
            name: Person's name
            linkedin_url: LinkedIn profile URL (if collecting data)
            profile_data: Pre-collected profile data (if already have it)
            custom_context: Additional context about this person
            
        Returns:
            Dict with analysis and generated messages
        """
        logger.info(f"Processing profile: {name}")
        
        result = {
            'name': name,
            'linkedin_url': linkedin_url,
            'timestamp': format_timestamp(),
            'status': 'pending'
        }
        
        try:
            # Step 1: Collect profile data if not provided
            if not profile_data:
                if not linkedin_url:
                    raise ValueError("Must provide either profile_data or linkedin_url")
                
                logger.info(f"Collecting profile data for {name}")
                collection_result = self.data_collector.collect_profile(linkedin_url, name)
                
                if collection_result.get('status') != 'success':
                    result['status'] = 'pending_data_collection'
                    result['message'] = collection_result.get('message')
                    return result
                
                profile_data = collection_result.get('profile_data')
                result['collection_method'] = collection_result.get('collection_method')
            
            # Step 2: Analyze profile
            self.rate_limiter.wait_if_needed()
            
            logger.info(f"Analyzing profile for {name}")
            analysis = self.analyzer.analyze(profile_data, name, custom_context)
            result['analysis'] = analysis
            
            # Check if we should proceed with outreach
            min_fit_score = self.config.get('quality', {}).get('min_personalization_score', 5)
            if not self.analyzer.should_proceed_with_outreach(analysis, min_fit_score):
                result['status'] = 'low_fit_score'
                result['fit_score'] = analysis.get('relevance_assessment', {}).get('fit_score')
                result['message'] = "Profile fit score below threshold, skipping outreach"
                logger.info(result['message'])
                return result
            
            # Step 3: Generate messages
            self.rate_limiter.wait_if_needed()
            
            logger.info(f"Generating messages for {name}")
            variants = self.message_generator.generate(analysis, custom_context)
            result['message_variants'] = variants
            
            # Select best variant
            best_variant = self.message_generator.get_best_variant(variants)
            result['recommended_message'] = best_variant
            
            # Format for LinkedIn
            formatted_message = self.message_generator.format_for_linkedin(best_variant, name)
            result['formatted_message'] = formatted_message
            
            result['status'] = 'success'
            logger.info(f"Successfully processed profile for {name}")
            
            # Optional: Add delay between profiles
            delay = self.config.get('rate_limiting', {}).get('delay_between_profiles', 0)
            if delay > 0:
                time.sleep(delay)
            
        except Exception as e:
            logger.error(f"Error processing profile for {name}: {e}")
            result['status'] = 'error'
            result['error'] = str(e)
        
        return result
    
    def batch_process(
        self,
        prospects_file: str = "data/prospects.csv",
        save_intermediate: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Process multiple profiles from a CSV file
        
        CSV Format:
            name,linkedin_url,notes
            
        Args:
            prospects_file: Path to CSV with prospect info
            save_intermediate: Save results after each profile
            
        Returns:
            List of results for all profiles
        """
        logger.info(f"Starting batch processing from {prospects_file}")
        
        # Read prospects
        prospects = self._load_prospects(prospects_file)
        logger.info(f"Loaded {len(prospects)} prospects")
        
        results = []
        
        for i, prospect in enumerate(prospects, 1):
            logger.info(f"\n{'='*60}")
            logger.info(f"Processing {i}/{len(prospects)}: {prospect['name']}")
            logger.info(f"{'='*60}")
            
            result = self.process_profile(
                name=prospect['name'],
                linkedin_url=prospect.get('linkedin_url'),
                custom_context=prospect.get('notes', '')
            )
            
            results.append(result)
            
            # Save intermediate results
            if save_intermediate:
                self._save_intermediate_result(result)
            
            # Progress update
            logger.info(f"Progress: {i}/{len(prospects)} completed")
        
        # Save final results
        self._save_batch_results(results)
        
        # Generate summary
        self._print_summary(results)
        
        return results
    
    def _load_prospects(self, filepath: str) -> List[Dict[str, str]]:
        """Load prospects from CSV file"""
        prospects = []
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    prospects.append(row)
        except FileNotFoundError:
            logger.warning(f"Prospects file not found: {filepath}")
            logger.info("Creating sample prospects file...")
            self._create_sample_prospects_file(filepath)
            logger.info(f"Please edit {filepath} and run again")
            return []
        
        return prospects
    
    def _create_sample_prospects_file(self, filepath: str):
        """Create a sample prospects CSV file"""
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        
        sample_data = [
            {
                'name': 'Jane Smith',
                'linkedin_url': 'https://www.linkedin.com/in/janesmith',
                'notes': 'Met at TechConf 2024'
            },
            {
                'name': 'John Doe',
                'linkedin_url': 'https://www.linkedin.com/in/johndoe',
                'notes': 'Referred by Sarah'
            }
        ]
        
        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=['name', 'linkedin_url', 'notes'])
            writer.writeheader()
            writer.writerows(sample_data)
        
        logger.info(f"Created sample file: {filepath}")
    
    def _save_intermediate_result(self, result: Dict[str, Any]):
        """Save individual result to JSON"""
        timestamp = result.get('timestamp', format_timestamp())
        name_slug = result['name'].lower().replace(' ', '_')
        filename = f"result_{name_slug}_{timestamp}.json"
        filepath = self.output_dir / filename
        
        save_json(result, str(filepath))
    
    def _save_batch_results(self, results: List[Dict[str, Any]]):
        """Save all results to CSV and JSON"""
        timestamp = format_timestamp()
        
        # Save full JSON
        json_file = self.output_dir / f"batch_results_{timestamp}.json"
        save_json(results, str(json_file))
        logger.info(f"Saved full results to {json_file}")
        
        # Save CSV summary
        csv_file = self.output_dir / f"messages_{timestamp}.csv"
        self._save_messages_csv(results, str(csv_file))
        logger.info(f"Saved messages to {csv_file}")
    
    def _save_messages_csv(self, results: List[Dict[str, Any]], filepath: str):
        """Save generated messages to CSV for easy review"""
        
        rows = []
        for result in results:
            if result.get('status') != 'success':
                continue
            
            analysis = result.get('analysis', {})
            best_msg = result.get('recommended_message', {})
            
            row = {
                'name': result.get('name'),
                'role': analysis.get('basic_info', {}).get('current_role', ''),
                'company': analysis.get('basic_info', {}).get('current_company', ''),
                'fit_score': analysis.get('relevance_assessment', {}).get('fit_score', ''),
                'best_angle': analysis.get('relevance_assessment', {}).get('best_angle_for_outreach', ''),
                'personalization_score': best_msg.get('personalization_score', ''),
                'message': sanitize_for_csv(result.get('formatted_message', '')),
                'conversation_hooks': sanitize_for_csv(
                    ', '.join(analysis.get('conversation_hooks', {}).get('recent_achievements', [])[:3])
                ),
                'linkedin_url': result.get('linkedin_url', ''),
                'status': result.get('status')
            }
            rows.append(row)
        
        if rows:
            with open(filepath, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    
    def _print_summary(self, results: List[Dict[str, Any]]):
        """Print summary of batch processing"""
        
        total = len(results)
        successful = sum(1 for r in results if r.get('status') == 'success')
        low_fit = sum(1 for r in results if r.get('status') == 'low_fit_score')
        errors = sum(1 for r in results if r.get('status') == 'error')
        pending = sum(1 for r in results if 'pending' in r.get('status', ''))
        
        avg_fit_score = 0
        if successful > 0:
            fit_scores = [
                r.get('analysis', {}).get('relevance_assessment', {}).get('fit_score', 0)
                for r in results if r.get('status') == 'success'
            ]
            avg_fit_score = sum(fit_scores) / len(fit_scores) if fit_scores else 0
        
        print("\n" + "="*60)
        print("BATCH PROCESSING SUMMARY")
        print("="*60)
        print(f"Total Profiles: {total}")
        print(f"Successful: {successful}")
        print(f"Low Fit Score (Skipped): {low_fit}")
        print(f"Errors: {errors}")
        print(f"Pending Data Collection: {pending}")
        print(f"\nAverage Fit Score: {avg_fit_score:.1f}/10")
        print("="*60)
        
        # Show top candidates
        if successful > 0:
            print("\nTOP CANDIDATES:")
            sorted_results = sorted(
                [r for r in results if r.get('status') == 'success'],
                key=lambda r: r.get('analysis', {}).get('relevance_assessment', {}).get('fit_score', 0),
                reverse=True
            )
            
            for i, result in enumerate(sorted_results[:5], 1):
                analysis = result.get('analysis', {})
                basic = analysis.get('basic_info', {})
                relevance = analysis.get('relevance_assessment', {})
                
                print(f"\n{i}. {result.get('name')}")
                print(f"   Role: {basic.get('current_role')} at {basic.get('current_company')}")
                print(f"   Fit Score: {relevance.get('fit_score')}/10")
                print(f"   Angle: {relevance.get('best_angle_for_outreach')}")


def main():
    """Main entry point for the agent"""
    import argparse
    
    parser = argparse.ArgumentParser(description='LinkedIn Outreach Agent')
    parser.add_argument(
        '--mode',
        choices=['single', 'batch'],
        default='batch',
        help='Processing mode'
    )
    parser.add_argument(
        '--prospects',
        default='data/prospects.csv',
        help='Path to prospects CSV file'
    )
    parser.add_argument(
        '--name',
        help='Name for single profile mode'
    )
    parser.add_argument(
        '--url',
        help='LinkedIn URL for single profile mode'
    )
    
    args = parser.parse_args()
    
    # Initialize agent
    agent = LinkedInOutreachAgent()
    
    if args.mode == 'single':
        if not args.name or not args.url:
            print("Error: --name and --url required for single mode")
            return
        
        result = agent.process_profile(args.name, args.url)
        
        if result.get('status') == 'success':
            print("\n" + "="*60)
            print("ANALYSIS SUMMARY")
            print("="*60)
            print(agent.analyzer.get_summary(result['analysis']))
            
            print("\n" + "="*60)
            print("RECOMMENDED MESSAGE")
            print("="*60)
            print(result.get('formatted_message'))
            
            # Save result
            filename = f"single_result_{args.name.lower().replace(' ', '_')}.json"
            save_json(result, str(agent.output_dir / filename))
            print(f"\nFull result saved to: {agent.output_dir / filename}")
        else:
            print(f"\nStatus: {result.get('status')}")
            print(f"Message: {result.get('message', 'N/A')}")
    
    else:  # batch mode
        results = agent.batch_process(args.prospects)
        
        if results:
            print(f"\nResults saved to: {agent.output_dir}")


if __name__ == "__main__":
    main()
