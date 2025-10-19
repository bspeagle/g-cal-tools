"""
Google Calendar Service Wrapper

Provides high-level interface for Google Calendar API operations.
"""

from typing import List, Dict, Optional, Any, Callable
from datetime import datetime
import time
from googleapiclient.errors import HttpError
from googleapiclient.http import BatchHttpRequest


class CalendarServiceError(Exception):
    """Custom exception for calendar service errors"""
    pass


class CalendarService:
    """Wrapper for Google Calendar API operations"""
    
    def __init__(self, service):
        """
        Initialize calendar service wrapper.
        
        Args:
            service: Authenticated Google Calendar API service instance
        """
        self.service = service
    
    def list_calendars(self) -> List[Dict[str, Any]]:
        """
        Retrieves list of all calendars accessible to the user.
        
        Returns:
            List of calendar dictionaries with id, summary, and access info
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            calendars = []
            page_token = None
            
            while True:
                calendar_list = self.service.calendarList().list(
                    pageToken=page_token
                ).execute()
                
                for calendar in calendar_list.get('items', []):
                    calendars.append({
                        'id': calendar['id'],
                        'summary': calendar.get('summary', 'Unnamed Calendar'),
                        'primary': calendar.get('primary', False),
                        'access_role': calendar.get('accessRole', 'unknown'),
                        'description': calendar.get('description', ''),
                    })
                
                page_token = calendar_list.get('nextPageToken')
                if not page_token:
                    break
            
            return calendars
            
        except HttpError as error:
            raise CalendarServiceError(f"Failed to list calendars: {error}")
    
    def get_calendar_info(self, calendar_id: str) -> Dict[str, Any]:
        """
        Gets detailed information about a specific calendar.
        
        Args:
            calendar_id: Calendar identifier
            
        Returns:
            Dictionary with calendar details
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            calendar = self.service.calendars().get(calendarId=calendar_id).execute()
            return calendar
        except HttpError as error:
            raise CalendarServiceError(f"Failed to get calendar info: {error}")
    
    def list_events(
        self, 
        calendar_id: str,
        time_min: Optional[str] = None,
        time_max: Optional[str] = None,
        single_events: bool = True
    ) -> List[Dict[str, Any]]:
        """
        Lists events from a calendar with optional time filtering.
        
        Args:
            calendar_id: Calendar identifier
            time_min: RFC3339 timestamp for earliest event start time (optional)
            time_max: RFC3339 timestamp for latest event start time (optional)
            single_events: If True, expand recurring events into instances
            
        Returns:
            List of event dictionaries
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            events = []
            page_token = None
            
            while True:
                params = {
                    'calendarId': calendar_id,
                    'singleEvents': single_events,
                    'orderBy': 'startTime' if single_events else None,
                    'pageToken': page_token,
                }
                
                if time_min:
                    params['timeMin'] = time_min
                if time_max:
                    params['timeMax'] = time_max
                
                # Remove None values
                params = {k: v for k, v in params.items() if v is not None}
                
                events_result = self.service.events().list(**params).execute()
                events.extend(events_result.get('items', []))
                
                page_token = events_result.get('nextPageToken')
                if not page_token:
                    break
            
            return events
            
        except HttpError as error:
            raise CalendarServiceError(f"Failed to list events: {error}")
    
    def create_event(
        self, 
        calendar_id: str, 
        event_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Creates a new event in the specified calendar.
        
        Args:
            calendar_id: Calendar identifier
            event_data: Event data dictionary matching Google Calendar API format
            
        Returns:
            Created event dictionary
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            event = self.service.events().insert(
                calendarId=calendar_id,
                body=event_data,
                supportsAttachments=True
            ).execute()
            return event
            
        except HttpError as error:
            raise CalendarServiceError(f"Failed to create event: {error}")
    
    def batch_create_events(
        self, 
        calendar_id: str, 
        events_data: List[Dict[str, Any]],
        batch_size: int = 50,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        Creates multiple events using Google's batch API.
        
        Args:
            calendar_id: Calendar identifier
            events_data: List of event data dictionaries
            batch_size: Number of requests per batch (max 100, default 50)
            progress_callback: Optional callback(completed, total) for progress
            
        Returns:
            Dictionary with success/failure counts and details
        """
        results = {
            'total': len(events_data),
            'success': 0,
            'failed': 0,
            'errors': []
        }
        
        # Process events in batches
        for i in range(0, len(events_data), batch_size):
            batch_events = events_data[i:i + batch_size]
            batch = self.service.new_batch_http_request()
            
            # Create callback for each request in batch
            def create_callback(event_summary):
                def callback(request_id, response, exception):
                    if exception:
                        results['failed'] += 1
                        results['errors'].append({
                            'event': event_summary,
                            'error': str(exception)
                        })
                    else:
                        results['success'] += 1
                return callback
            
            # Add all events to the batch
            for event_data in batch_events:
                request = self.service.events().insert(
                    calendarId=calendar_id,
                    body=event_data,
                    supportsAttachments=True
                )
                batch.add(request, callback=create_callback(
                    event_data.get('summary', 'Unknown')
                ))
            
            # Execute the batch with retry logic
            max_retries = 3
            retry_delay = 2  # seconds
            
            for attempt in range(max_retries):
                try:
                    batch.execute()
                    break  # Success, exit retry loop
                except HttpError as e:
                    if e.resp.status == 403 and 'rateLimitExceeded' in str(e):
                        if attempt < max_retries - 1:
                            # Rate limit hit, wait and retry
                            time.sleep(retry_delay * (2 ** attempt))  # Exponential backoff
                            continue
                        else:
                            # Max retries reached, mark as failed
                            failed_count = len(batch_events)
                            results['failed'] += failed_count
                            results['errors'].append({
                                'event': 'Batch request',
                                'error': f'Rate limit exceeded after {max_retries} retries'
                            })
                    else:
                        # Other error, mark as failed
                        failed_count = len(batch_events)
                        results['failed'] += failed_count
                        results['errors'].append({
                            'event': 'Batch request',
                            'error': f'Batch failed: {str(e)}'
                        })
                        break
                except Exception as e:
                    # Non-HTTP error
                    failed_count = len(batch_events)
                    results['failed'] += failed_count
                    results['errors'].append({
                        'event': 'Batch request',
                        'error': f'Batch failed: {str(e)}'
                    })
                    break
            
            # Add delay between batches to respect rate limits
            if i + batch_size < len(events_data):
                time.sleep(1.2)  # 1.2 seconds between batches = ~50 requests/min
            
            # Report progress
            if progress_callback:
                completed = min(i + batch_size, len(events_data))
                progress_callback(completed, len(events_data))
        
        return results
