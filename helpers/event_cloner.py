"""
Event Cloning Helper

Handles cloning events between Google Calendars with field preservation.
"""

from typing import List, Dict, Any, Optional, Set
from datetime import datetime
from copy import deepcopy
import hashlib
import json


class EventCloner:
    """Handles cloning of Google Calendar events"""
    
    # Fields to exclude when cloning (read-only or system-generated)
    EXCLUDED_FIELDS = {
        'kind', 'etag', 'id', 'status', 'htmlLink', 'created', 'updated',
        'creator', 'organizer', 'iCalUID', 'sequence', 'recurringEventId',
        'originalStartTime', 'hangoutLink'
    }
    
    # Fields to preserve when cloning
    PRESERVED_FIELDS = {
        'summary', 'description', 'location', 'colorId', 'start', 'end',
        'recurrence', 'transparency', 'visibility', 'attendees', 'reminders',
        'attachments', 'extendedProperties', 'conferenceData', 'gadget',
        'anyoneCanAddSelf', 'guestsCanInviteOthers', 'guestsCanModify',
        'guestsCanSeeOtherGuests', 'source', 'endTimeUnspecified'
    }
    
    def __init__(self, calendar_service):
        """
        Initialize event cloner.
        
        Args:
            calendar_service: CalendarService instance
        """
        self.calendar_service = calendar_service
    
    def _create_event_signature(self, event: Dict[str, Any]) -> str:
        """
        Creates a unique signature for an event based on key fields.
        
        Args:
            event: Event dictionary
            
        Returns:
            MD5 hash signature of the event
        """
        # Use summary, start, and end as the signature components
        signature_data = {
            'summary': event.get('summary', ''),
            'start': event.get('start', {}),
            'end': event.get('end', {})
        }
        
        signature_str = json.dumps(signature_data, sort_keys=True)
        return hashlib.md5(signature_str.encode()).hexdigest()
    
    def _get_existing_event_signatures(self, calendar_id: str) -> Set[str]:
        """
        Gets signatures of all existing events in a calendar.
        
        Args:
            calendar_id: Calendar identifier
            
        Returns:
            Set of event signatures
        """
        signatures = set()
        try:
            events = self.calendar_service.list_events(
                calendar_id=calendar_id,
                single_events=True
            )
            for event in events:
                if event.get('status') != 'cancelled':
                    signatures.add(self._create_event_signature(event))
        except Exception:
            pass  # If we can't fetch existing events, proceed without dedup
        return signatures
    
    def prepare_event_for_cloning(self, event: Dict[str, Any]) -> Dict[str, Any]:
        """
        Prepares an event for cloning by removing read-only fields.
        
        Args:
            event: Original event dictionary
            
        Returns:
            Cleaned event dictionary ready for insertion
        """
        cloned_event = {}
        
        # Copy only the fields we want to preserve
        for field in self.PRESERVED_FIELDS:
            if field in event:
                cloned_event[field] = deepcopy(event[field])
        
        # Handle attendees specially - reset response status
        if 'attendees' in cloned_event:
            for attendee in cloned_event['attendees']:
                # Remove organizer flag and response status
                attendee.pop('organizer', None)
                attendee.pop('self', None)
                attendee['responseStatus'] = 'needsAction'
        
        # Ensure required fields exist
        if 'start' not in cloned_event or 'end' not in cloned_event:
            raise ValueError("Event missing required start/end time")
        
        return cloned_event
    
    def clone_events(
        self,
        source_calendar_id: str,
        destination_calendar_id: str,
        time_min: Optional[str] = None,
        time_max: Optional[str] = None,
        include_attendees: bool = True,
        include_reminders: bool = True,
        progress_callback: Optional[Any] = None
    ) -> Dict[str, Any]:
        """
        Clones events from source calendar to destination calendar using batch API.
        
        Args:
            source_calendar_id: Source calendar identifier
            destination_calendar_id: Destination calendar identifier
            time_min: RFC3339 timestamp for earliest event (optional)
            time_max: RFC3339 timestamp for latest event (optional)
            include_attendees: Whether to copy attendee information
            include_reminders: Whether to copy reminder settings
            progress_callback: Optional callback(completed, total) for progress
            
        Returns:
            Dictionary with cloning statistics and results
        """
        results = {
            'total_events': 0,
            'cloned': 0,
            'skipped': 0,
            'failed': 0,
            'errors': []
        }
        
        # Get existing event signatures from destination to prevent duplicates
        existing_signatures = self._get_existing_event_signatures(destination_calendar_id)
        
        # Fetch events from source calendar
        try:
            events = self.calendar_service.list_events(
                calendar_id=source_calendar_id,
                time_min=time_min,
                time_max=time_max,
                single_events=True  # Expand recurring events
            )
            results['total_events'] = len(events)
        except Exception as e:
            results['errors'].append({
                'step': 'fetch_events',
                'error': str(e)
            })
            return results
        
        # Prepare all events for cloning
        events_to_clone = []
        for event in events:
            try:
                # Skip cancelled events
                if event.get('status') == 'cancelled':
                    results['skipped'] += 1
                    continue
                
                # Check for duplicates
                event_signature = self._create_event_signature(event)
                if event_signature in existing_signatures:
                    results['skipped'] += 1
                    continue
                
                # Prepare event for cloning
                cloned_event = self.prepare_event_for_cloning(event)
                
                # Apply filters
                if not include_attendees:
                    cloned_event.pop('attendees', None)
                
                if not include_reminders:
                    cloned_event.pop('reminders', None)
                
                events_to_clone.append(cloned_event)
                
            except Exception as e:
                results['failed'] += 1
                results['skipped'] += 1
                results['errors'].append({
                    'event': event.get('summary', 'Unknown Event'),
                    'start': event.get('start', {}).get('dateTime', 'Unknown'),
                    'error': f'Prepare failed: {str(e)}'
                })
        
        # Batch create all events
        if events_to_clone:
            batch_results = self.calendar_service.batch_create_events(
                calendar_id=destination_calendar_id,
                events_data=events_to_clone,
                batch_size=50,
                progress_callback=progress_callback
            )
            
            results['cloned'] = batch_results['success']
            results['failed'] += batch_results['failed']
            results['errors'].extend(batch_results['errors'])
        
        return results
    
    def get_event_summary(self, event: Dict[str, Any]) -> str:
        """
        Creates a human-readable summary of an event.
        
        Args:
            event: Event dictionary
            
        Returns:
            Formatted event summary string
        """
        summary = event.get('summary', '(No title)')
        start = event.get('start', {})
        
        # Get start time
        if 'dateTime' in start:
            start_time = start['dateTime']
        elif 'date' in start:
            start_time = start['date']
        else:
            start_time = 'Unknown time'
        
        return f"{summary} @ {start_time}"
    
    def count_events_in_range(
        self,
        calendar_id: str,
        time_min: Optional[str] = None,
        time_max: Optional[str] = None
    ) -> int:
        """
        Counts events in a calendar within the specified time range.
        
        Args:
            calendar_id: Calendar identifier
            time_min: RFC3339 timestamp for earliest event (optional)
            time_max: RFC3339 timestamp for latest event (optional)
            
        Returns:
            Number of events found
        """
        try:
            events = self.calendar_service.list_events(
                calendar_id=calendar_id,
                time_min=time_min,
                time_max=time_max,
                single_events=True
            )
            # Exclude cancelled events
            active_events = [e for e in events if e.get('status') != 'cancelled']
            return len(active_events)
        except Exception:
            return 0
