"""
Google Calendar Service Wrapper

Provides high-level interface for Google Calendar API operations.
"""

from typing import List, Dict, Optional, Any, Callable
from datetime import datetime
import time
from googleapiclient.errors import HttpError
from googleapiclient.http import BatchHttpRequest

from .config import BATCH_SIZE, BATCH_DELAY_SECONDS, MAX_RETRIES, RETRY_DELAY_SECONDS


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
    
    def update_event(
        self, 
        calendar_id: str, 
        event_id: str,
        event_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Updates an existing event in the specified calendar.
        
        Args:
            calendar_id: Calendar identifier
            event_id: Event identifier to update
            event_data: Updated event data dictionary
            
        Returns:
            Updated event dictionary
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            event = self.service.events().update(
                calendarId=calendar_id,
                eventId=event_id,
                body=event_data
            ).execute()
            return event
            
        except HttpError as error:
            raise CalendarServiceError(f"Failed to update event: {error}")
    
    def delete_event(
        self, 
        calendar_id: str, 
        event_id: str
    ) -> None:
        """
        Deletes an event from the specified calendar.
        
        Args:
            calendar_id: Calendar identifier
            event_id: Event identifier to delete
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            self.service.events().delete(
                calendarId=calendar_id,
                eventId=event_id
            ).execute()
            
        except HttpError as error:
            raise CalendarServiceError(f"Failed to delete event: {error}")
    
    def search_events_by_title(
        self, 
        calendar_id: str,
        title_query: str,
        time_min: Optional[str] = None,
        time_max: Optional[str] = None,
        case_sensitive: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Searches for events by title/summary text.
        Uses list_events() and filters results by title match.
        
        Args:
            calendar_id: Calendar identifier
            title_query: Text to search for in event titles
            time_min: RFC3339 timestamp for earliest event (optional)
            time_max: RFC3339 timestamp for latest event (optional)
            case_sensitive: Whether search should be case-sensitive
            
        Returns:
            List of matching events
            
        Raises:
            CalendarServiceError: If API call fails
        """
        try:
            # Get all events in the time range
            all_events = self.list_events(
                calendar_id=calendar_id,
                time_min=time_min,
                time_max=time_max
            )
            
            # Filter by title match
            matching_events = []
            for event in all_events:
                summary = event.get('summary', '')
                
                # Perform case-sensitive or case-insensitive search
                if case_sensitive:
                    if title_query in summary:
                        matching_events.append(event)
                else:
                    if title_query.lower() in summary.lower():
                        matching_events.append(event)
            
            return matching_events
            
        except CalendarServiceError:
            raise  # Re-raise calendar service errors
        except Exception as error:
            raise CalendarServiceError(f"Failed to search events: {error}")
    
    def batch_create_events(
        self, 
        calendar_id: str, 
        events_data: List[Dict[str, Any]],
        batch_size: Optional[int] = None,
        progress_callback: Optional[Callable[[int, int], None]] = None
    ) -> Dict[str, Any]:
        """
        Creates multiple events using Google's batch API.
        
        Args:
            calendar_id: Calendar identifier
            events_data: List of event data dictionaries
            batch_size: Number of requests per batch (uses env config if not specified)
            progress_callback: Optional callback(completed, total) for progress
            
        Returns:
            Dictionary with success/failure counts and details
        """
        # Use configured batch size if not specified
        if batch_size is None:
            batch_size = BATCH_SIZE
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
            for attempt in range(MAX_RETRIES):
                try:
                    batch.execute()
                    break  # Success, exit retry loop
                except HttpError as e:
                    if e.resp.status == 403 and 'rateLimitExceeded' in str(e):
                        if attempt < MAX_RETRIES - 1:
                            # Rate limit hit, wait and retry
                            time.sleep(RETRY_DELAY_SECONDS * (2 ** attempt))  # Exponential backoff
                            continue
                        else:
                            # Max retries reached, mark as failed
                            failed_count = len(batch_events)
                            results['failed'] += failed_count
                            results['errors'].append({
                                'event': 'Batch request',
                                'error': f'Rate limit exceeded after {MAX_RETRIES} retries'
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
                time.sleep(BATCH_DELAY_SECONDS)
            
            # Report progress
            if progress_callback:
                completed = min(i + batch_size, len(events_data))
                progress_callback(completed, len(events_data))
        
        return results
