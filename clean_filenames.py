#!/usr/bin/env python3
"""
Clean Photo Filenames Script
Renames photo files from the verbose format to clean ISO8601 timestamp format.

From: 2025-07_0e33f6cf-52dd-449a-8a6e-b7a732af08c3_2025-07-10T09-11-12.295-07-00.jpg
To:   2025-07-10T09-11-12.295.jpg
"""

import os
import re
from pathlib import Path


def parse_filename(filename):
    """
    Parse the filename to extract the ISO8601 timestamp.
    
    Pattern: YYYY-MM_UUID_YYYY-MM-DDTHH-MM-SS.mmm-TZ-TZ.ext
    
    Returns: (timestamp, extension) or (None, None) if pattern doesn't match
    """
    # Pattern: month_uuid_timestamp.extension
    # timestamp format: YYYY-MM-DDTHH-MM-SS.mmm-TZ-TZ
    pattern = r'^\d{4}-\d{2}_[a-f0-9\-]{36}_(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}\.\d{3})-\d{2}-\d{2}\.(\w+)$'
    
    match = re.match(pattern, filename)
    if match:
        timestamp = match.group(1)  # The ISO8601 timestamp part (without timezone)
        extension = match.group(2)  # File extension
        return timestamp, extension
    
    return None, None


def generate_new_filename(timestamp, extension, root_path):
    """
    Generate the new clean filename from timestamp and extension.
    If file exists, append (1), (2), etc.
    
    Args:
        timestamp: ISO8601 timestamp string
        extension: File extension
        root_path: Directory path where file will be saved
        
    Returns:
        Unique filename that doesn't exist yet
    """
    base_name = f"{timestamp}.{extension}"
    target_path = Path(root_path) / base_name
    
    # If file doesn't exist, use it
    if not target_path.exists():
        return base_name
    
    # File exists, find next available number
    counter = 1
    while True:
        new_name = f"{timestamp} ({counter}).{extension}"
        target_path = Path(root_path) / new_name
        if not target_path.exists():
            return new_name
        counter += 1
        
        # Safety limit to prevent infinite loop
        if counter > 1000:
            # Fallback to UUID-based name
            import uuid
            return f"{timestamp}_{uuid.uuid4().hex[:8]}.{extension}"


def rename_photos(base_dir='photos', dry_run=True):
    """
    Rename all photos in the directory tree to clean ISO8601 format.
    
    Args:
        base_dir: Base directory containing photos
        dry_run: If True, only show what would be renamed without actually renaming
    """
    base_path = Path(base_dir)
    
    if not base_path.exists():
        print(f"Error: Directory '{base_dir}' does not exist")
        return
    
    # Statistics
    total_files = 0
    matching_files = 0
    renamed_files = 0
    duplicates_handled = 0
    errors = 0
    
    print(f"{'=' * 80}")
    print(f"Clean Photo Filenames")
    print(f"{'=' * 80}")
    print(f"Base directory: {base_path.absolute()}")
    print(f"Mode: {'DRY RUN (no changes will be made)' if dry_run else 'LIVE (files will be renamed)'}")
    print(f"{'=' * 80}")
    print()
    
    # Walk through all subdirectories
    for root, dirs, files in os.walk(base_path):
        for filename in files:
            total_files += 1
            
            # Skip non-image files
            if not filename.lower().endswith(('.jpg', '.jpeg', '.png', '.gif')):
                continue
            
            # Try to parse the filename
            timestamp, extension = parse_filename(filename)
            
            if timestamp and extension:
                matching_files += 1
                new_filename = generate_new_filename(timestamp, extension, root)
                old_path = Path(root) / filename
                new_path = Path(root) / new_filename
                
                # Check if we added a duplicate number
                if ' (' in new_filename:
                    duplicates_handled += 1
                
                if dry_run:
                    print(f"✓  Would rename: {filename}")
                    print(f"   → {new_filename}")
                    print(f"   Location: {root}")
                else:
                    try:
                        old_path.rename(new_path)
                        print(f"✓  Renamed: {filename}")
                        print(f"   → {new_filename}")
                        print(f"   Location: {root}")
                        renamed_files += 1
                    except Exception as e:
                        print(f"✗  ERROR: {filename}")
                        print(f"   Error: {e}")
                        print(f"   Location: {root}")
                        errors += 1
                
                print()
            else:
                # File doesn't match pattern - skip silently
                pass
    
    # Summary
    print(f"{'=' * 80}")
    print(f"Summary")
    print(f"{'=' * 80}")
    print(f"Total files scanned: {total_files}")
    print(f"Files matching pattern: {matching_files}")
    
    if dry_run:
        print(f"Would be renamed: {matching_files}")
        if duplicates_handled > 0:
            print(f"Duplicate timestamps handled: {duplicates_handled} (will add (1), (2), etc.)")
        print()
        print(f"💡 To actually rename files, run with --live flag:")
        print(f"   python3 clean_filenames.py --live")
    else:
        print(f"Files renamed: {renamed_files}")
        if duplicates_handled > 0:
            print(f"Duplicate timestamps handled: {duplicates_handled} (added (1), (2), etc.)")
        print(f"Errors: {errors}")
    
    print(f"{'=' * 80}")


def main():
    import sys
    
    # Check for --live flag
    dry_run = True
    if '--live' in sys.argv or '--no-dry-run' in sys.argv:
        dry_run = False
        print()
        print("⚠️  WARNING: Running in LIVE mode - files will be renamed!")
        print()
        response = input("Are you sure you want to continue? (yes/no): ")
        if response.lower() != 'yes':
            print("Aborted.")
            return
        print()
    
    # Check for custom base directory
    base_dir = 'photos'
    for arg in sys.argv[1:]:
        if not arg.startswith('--'):
            base_dir = arg
            break
    
    rename_photos(base_dir=base_dir, dry_run=dry_run)


if __name__ == "__main__":
    main()
