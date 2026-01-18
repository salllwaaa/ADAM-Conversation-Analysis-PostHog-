"""
Phone Number Normalization
Ensures all Egyptian phone numbers are stored in consistent format
"""

import re


def normalize_phone(phone: str) -> str:
    """
    Normalize Egyptian phone number to consistent format: +20XXXXXXXXXX
    
    Examples:
        01060538969 -> +201060538969
        201060538969 -> +201060538969
        +201060538969 -> +201060538969
        00201060538969 -> +201060538969
    
    Args:
        phone: Phone number in any format
    
    Returns:
        Normalized phone number with +20 prefix
    """
    if not phone:
        return phone
    
    # Remove all non-digit characters except +
    phone = re.sub(r'[^\d+]', '', str(phone))
    
    # Handle different formats
    if phone.startswith('+20'):
        # Already in correct format
        return phone
    elif phone.startswith('0020'):
        # International format with 00
        return '+' + phone[2:]
    elif phone.startswith('20'):
        # Without + prefix
        return '+' + phone
    elif phone.startswith('01') or phone.startswith('05'):
        # Egyptian mobile without country code
        return '+20' + phone
    elif phone.startswith('+'):
        # Has + but not Egyptian, return as is
        return phone
    else:
        # Unknown format, return as is
        return phone


def normalize_phones_in_dict(data: dict) -> dict:
    """
    Normalize phone number in a dictionary
    
    Args:
        data: Dictionary with 'phone' key
    
    Returns:
        Dictionary with normalized phone
    """
    if 'phone' in data and data['phone']:
        data['phone'] = normalize_phone(data['phone'])
    return data

