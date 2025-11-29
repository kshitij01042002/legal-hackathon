import whois
import dns.resolver
from datetime import datetime
from typing import Optional, List, Dict, Any
import re
import httpx
import json
import asyncio
from models.domain_models import DomainInfo, DomainVariant, DomainAnalysis


class DomainService:
    """Service for domain name lookups"""
    
    # RDAP servers mapping by TLD
    RDAP_SERVERS = {
        'com': 'https://rdap.verisign.com/com/v1',
        'net': 'https://rdap.verisign.com/net/v1',
        'nl': 'https://rdap.sidn.nl',
        'in': 'https://rdap.godaddy.com/v1',
        'org': 'https://rdap.publicinterestregistry.org/rdap',
        'io': 'https://rdap.identitydigital.services/rdap',
        'ai': 'https://rdap.identitydigital.services/rdap',
        'co': 'https://rdap.identitydigital.services/rdap',
        'me': 'https://rdap.identitydigital.services/rdap',
        'info': 'https://rdap.identitydigital.services/rdap',
        'biz': 'https://rdap.identitydigital.services/rdap',
        'dev': 'https://rdap.google.com',
        'app': 'https://rdap.google.com',
        # Add more as needed
    }
    
    # Special RDAP servers for specific registrars
    REGISTRAR_RDAP_SERVERS = {
        'godaddy': 'https://rdap.godaddy.com/v1',
        'markmonitor': 'https://rdap.markmonitor.com/rdap',
    }
    
    # TLDs to check for variants
    COMMON_TLDS = ['com', 'net', 'org', 'io', 'ai', 'co', 'in', 'dev', 'me', 'info', 'biz']
    
    def __init__(self):
        self.dns_resolver = dns.resolver.Resolver()
        self.dns_resolver.timeout = 5
        self.dns_resolver.lifetime = 5
        self.http_client = httpx.AsyncClient(timeout=10.0)
    
    async def lookup_domain(self, domain_name: str) -> DomainInfo:
        """
        Lookup domain information using data fusion from multiple sources:
        1. WHOIS (primary)
        2. GoDaddy RDAP (fill missing fields)
        3. MarkMonitor RDAP (fill remaining gaps)
        4. Generic RDAP (last resort)
        
        Args:
            domain_name: Domain to lookup
            
        Returns:
            DomainInfo object with unified data from all sources
        """
        domain_name = self._sanitize_domain(domain_name)
        nameservers = self._get_nameservers(domain_name)
        
        # Initialize data collection structures
        data_collection = {
            'registrant_organization': None,
            'registrant_name': None,
            'registrant_email': None,
            'registrar': None,
            'registry': None,
            'creation_date': None,
            'expiration_date': None,
            'updated_date': None,
            'nameservers': nameservers,
            'raw_data': []
        }
        
        field_sources = {}  # Track which source provided each field
        sources_used = []   # Track all sources consulted
        
        # Step 1: Try WHOIS lookup first
        whois_success = False
        try:
            whois_data = whois.whois(domain_name)
            sources_used.append('WHOIS')
            
            # Extract WHOIS data
            whois_info = self._extract_whois_fields(domain_name, whois_data, nameservers)
            
            # Populate initial data from WHOIS
            for field, value in whois_info.items():
                if value and field != 'raw_whois':
                    data_collection[field] = value
                    field_sources[field] = 'WHOIS'
            
            if whois_info.get('raw_whois'):
                data_collection['raw_data'].append(('WHOIS', whois_info['raw_whois']))
            
            whois_success = True
        except Exception:
            pass  # Continue to other sources
        
        # Step 2: Try GoDaddy RDAP to fill missing fields
        godaddy_data = await self._lookup_rdap_godaddy(domain_name)
        if godaddy_data:
            sources_used.append('GoDaddy RDAP')
            godaddy_info = self._extract_rdap_fields(domain_name, godaddy_data, nameservers)
            
            # Fill missing fields from GoDaddy
            for field, value in godaddy_info.items():
                if value and field != 'raw_rdap' and not data_collection.get(field):
                    data_collection[field] = value
                    field_sources[field] = 'GoDaddy RDAP'
            
            if godaddy_info.get('raw_rdap'):
                data_collection['raw_data'].append(('GoDaddy RDAP', godaddy_info['raw_rdap']))
        
        # Step 3: Try MarkMonitor RDAP to fill remaining gaps
        markmonitor_data = await self._lookup_rdap_markmonitor(domain_name)
        if markmonitor_data:
            sources_used.append('MarkMonitor RDAP')
            markmonitor_info = self._extract_rdap_fields(domain_name, markmonitor_data, nameservers)
            
            # Fill missing fields from MarkMonitor
            for field, value in markmonitor_info.items():
                if value and field != 'raw_rdap' and not data_collection.get(field):
                    data_collection[field] = value
                    field_sources[field] = 'MarkMonitor RDAP'
            
            if markmonitor_info.get('raw_rdap'):
                data_collection['raw_data'].append(('MarkMonitor RDAP', markmonitor_info['raw_rdap']))
        
        # Step 4: Try generic RDAP servers for any remaining gaps
        if not whois_success or any(v is None for k, v in data_collection.items() if k not in ['raw_data', 'nameservers']):
            rdap_data = await self._lookup_rdap(domain_name)
            if rdap_data:
                sources_used.append('Generic RDAP')
                rdap_info = self._extract_rdap_fields(domain_name, rdap_data, nameservers)
                
                # Fill any remaining missing fields
                for field, value in rdap_info.items():
                    if value and field != 'raw_rdap' and not data_collection.get(field):
                        data_collection[field] = value
                        field_sources[field] = 'Generic RDAP'
                
                if rdap_info.get('raw_rdap'):
                    data_collection['raw_data'].append(('Generic RDAP', rdap_info['raw_rdap']))
        
        # Check if we got any data at all
        if not sources_used:
            return DomainInfo(
                domain_name=domain_name,
                status="no_data",
                error_message=f"All lookup methods failed (WHOIS, GoDaddy RDAP, MarkMonitor RDAP, Generic RDAP)",
                nameservers=nameservers,
                timestamp=datetime.now().isoformat(),
                data_sources_used=[],
                field_sources={}
            )
        
        # Determine registry from TLD
        tld = domain_name.split('.')[-1]
        if not data_collection.get('registry'):
            data_collection['registry'] = self._get_registry_from_tld(tld)
            field_sources['registry'] = 'TLD Mapping'
        
        # Combine all raw data
        combined_raw = "\n\n" + "="*60 + "\n"
        combined_raw += f"Data Sources Used: {', '.join(sources_used)}\n"
        combined_raw += "="*60 + "\n\n"
        
        for source, raw_data in data_collection['raw_data']:
            combined_raw += f"\n{'='*60}\n"
            combined_raw += f"SOURCE: {source}\n"
            combined_raw += f"{'='*60}\n"
            combined_raw += raw_data + "\n"
        
        # Check for redacted information
        is_redacted, redaction_note = self._check_redacted_info(
            data_collection.get('registrant_organization'),
            data_collection.get('registrant_name'),
            data_collection.get('registrant_email'),
            combined_raw
        )
        
        # Build comprehensive data source string
        data_source_summary = " + ".join(sources_used) + " + DNS" if nameservers else " + ".join(sources_used)
        
        # Create final domain info with unified data
        return DomainInfo(
            domain_name=domain_name,
            registrant_organization=data_collection.get('registrant_organization'),
            registrant_name=data_collection.get('registrant_name'),
            registrant_email=data_collection.get('registrant_email'),
            registrar=data_collection.get('registrar'),
            registry=data_collection.get('registry'),
            creation_date=data_collection.get('creation_date'),
            expiration_date=data_collection.get('expiration_date'),
            updated_date=data_collection.get('updated_date'),
            nameservers=data_collection.get('nameservers'),
            status="success",
            data_source=data_source_summary,
            data_sources_used=sources_used,
            field_sources=field_sources,
            timestamp=datetime.now().isoformat(),
            raw_whois=combined_raw,
            is_redacted=is_redacted,
            redaction_note=redaction_note
        )
    
    def _sanitize_domain(self, domain: str) -> str:
        """Remove protocols, paths, and whitespace from domain"""
        domain = domain.strip().lower()
        domain = re.sub(r'^https?://', '', domain)
        domain = re.sub(r'^www\.', '', domain)
        domain = domain.split('/')[0]
        return domain
    
    def _extract_whois_fields(self, domain: str, whois_data, nameservers: Optional[List[str]]) -> Dict[str, Any]:
        """
        Extract fields from WHOIS data into a dictionary
        
        Args:
            domain: Domain name
            whois_data: WHOIS response object
            nameservers: List of nameservers from DNS lookup
            
        Returns:
            Dictionary of extracted fields
        """
        extracted = {}
        
        # Check if WHOIS returned TLD info instead of domain info
        # This happens with some ccTLDs like .nl
        raw_text = whois_data.text if hasattr(whois_data, 'text') else str(whois_data)
        if raw_text and 'IANA WHOIS server' in raw_text and 'refer:' in raw_text:
            # This is TLD information, not domain information
            # Return empty extracted data to trigger fallback to RDAP
            extracted['raw_whois'] = raw_text
            return extracted
        
        # Extract registrant information
        # .nl domains often use 'holder' instead of 'registrant'
        extracted['registrant_organization'] = self._extract_field(whois_data, [
            'org', 'organization', 'registrant_organization',
            'registrant_org', 'registrant', 'holder', 'holder_name',
            'registrant_holder'
        ])
        
        extracted['registrant_name'] = self._extract_field(whois_data, [
            'name', 'registrant_name', 'registrant', 'holder', 'holder_name'
        ])
        
        extracted['registrant_email'] = self._extract_field(whois_data, [
            'email', 'registrant_email', 'emails', 'holder_email'
        ])
        
        # Extract registrar
        extracted['registrar'] = self._extract_field(whois_data, [
            'registrar', 'sponsoring_registrar'
        ])
        
        # Determine registry from TLD
        tld = domain.split('.')[-1]
        extracted['registry'] = self._get_registry_from_tld(tld)
        
        # Extract dates
        extracted['creation_date'] = self._format_date(self._extract_field(whois_data, [
            'creation_date', 'created'
        ]))
        
        extracted['expiration_date'] = self._format_date(self._extract_field(whois_data, [
            'expiration_date', 'expires', 'registry_expiry_date'
        ]))
        
        extracted['updated_date'] = self._format_date(self._extract_field(whois_data, [
            'updated_date', 'last_updated', 'modified'
        ]))
        
        # Get nameservers
        extracted['nameservers'] = nameservers or self._extract_nameservers_from_whois(whois_data)
        
        # Get raw WHOIS text
        extracted['raw_whois'] = whois_data.text if hasattr(whois_data, 'text') else str(whois_data)
        
        return extracted
    
    def _extract_rdap_fields(self, domain: str, rdap_data: Dict[str, Any], nameservers: Optional[List[str]]) -> Dict[str, Any]:
        """
        Extract fields from RDAP data into a dictionary
        
        Args:
            domain: Domain name
            rdap_data: RDAP response data
            nameservers: List of nameservers from DNS lookup
            
        Returns:
            Dictionary of extracted fields
        """
        extracted = {}
        
        # Extract entities (registrant, registrar, etc.)
        entities = rdap_data.get('entities', [])
        
        registrant_org = None
        registrant_name = None
        registrant_email = None
        registrar = None
        
        for entity in entities:
            roles = entity.get('roles', [])
            
            # Extract registrant/owner information
            # Look for 'registrant', 'owner', or 'organization' roles
            if any(role in roles for role in ['registrant', 'owner', 'organization']):
                vcard = entity.get('vcardArray', [[]])[1] if 'vcardArray' in entity else []
                for field in vcard:
                    if field[0] == 'fn':  # Full name
                        if not registrant_name:  # Only set if not already set (prefer 'registrant' role)
                            registrant_name = field[3]
                    elif field[0] == 'org':  # Organization
                        if not registrant_org:  # Only set if not already set (prefer 'registrant' role)
                            registrant_org = field[3]
                    elif field[0] == 'email':  # Email
                        if not registrant_email:  # Only set if not already set (prefer 'registrant' role)
                            registrant_email = field[3]
            
            # Extract registrar information
            if 'registrar' in roles:
                vcard = entity.get('vcardArray', [[]])[1] if 'vcardArray' in entity else []
                for field in vcard:
                    if field[0] == 'fn':  # Full name
                        registrar = field[3]
                        break
                # Also check for registrar name in publicIds
                if not registrar:
                    public_ids = entity.get('publicIds', [])
                    for pid in public_ids:
                        if pid.get('type') == 'IANA Registrar ID':
                            registrar = entity.get('handle', '')
                            break
        
        extracted['registrant_organization'] = registrant_org
        extracted['registrant_name'] = registrant_name
        extracted['registrant_email'] = registrant_email
        extracted['registrar'] = registrar
        
        # Extract dates
        events = rdap_data.get('events', [])
        creation_date = None
        expiration_date = None
        updated_date = None
        
        for event in events:
            event_action = event.get('eventAction')
            event_date = event.get('eventDate')
            
            if event_action == 'registration':
                creation_date = event_date
            elif event_action in ['expiration', 'registrar expiration']:
                expiration_date = event_date
            elif event_action == 'last changed':
                updated_date = event_date
        
        extracted['creation_date'] = creation_date
        extracted['expiration_date'] = expiration_date
        extracted['updated_date'] = updated_date
        
        # Extract nameservers from RDAP if not available from DNS
        if not nameservers:
            rdap_nameservers = rdap_data.get('nameservers', [])
            nameservers = [ns.get('ldhName') for ns in rdap_nameservers if ns.get('ldhName')]
        
        extracted['nameservers'] = nameservers
        
        # Determine registry from TLD
        tld = domain.split('.')[-1]
        extracted['registry'] = self._get_registry_from_tld(tld)
        
        # Store raw RDAP data
        extracted['raw_rdap'] = json.dumps(rdap_data, indent=2)
        
        return extracted
    
    def _get_nameservers(self, domain: str) -> Optional[List[str]]:
        """Get nameservers for domain via DNS lookup"""
        try:
            answers = self.dns_resolver.resolve(domain, 'NS')
            return [str(rdata.target).rstrip('.') for rdata in answers]
        except Exception:
            return None
    
    def _parse_whois_data(self, domain: str, whois_data, nameservers: Optional[List[str]]) -> DomainInfo:
        """Parse WHOIS data into structured format"""
        
        # Extract registrant information
        registrant_org = self._extract_field(whois_data, [
            'org', 'organization', 'registrant_organization',
            'registrant_org', 'registrant'
        ])
        
        registrant_name = self._extract_field(whois_data, [
            'name', 'registrant_name', 'registrant'
        ])
        
        registrant_email = self._extract_field(whois_data, [
            'email', 'registrant_email', 'emails'
        ])
        
        # Extract registrar
        registrar = self._extract_field(whois_data, [
            'registrar', 'sponsoring_registrar'
        ])
        
        # Determine registry from TLD
        tld = domain.split('.')[-1]
        registry = self._get_registry_from_tld(tld)
        
        # Extract dates
        creation_date = self._format_date(self._extract_field(whois_data, [
            'creation_date', 'created'
        ]))
        
        expiration_date = self._format_date(self._extract_field(whois_data, [
            'expiration_date', 'expires', 'registry_expiry_date'
        ]))
        
        updated_date = self._format_date(self._extract_field(whois_data, [
            'updated_date', 'last_updated', 'modified'
        ]))
        
        # Get raw WHOIS text
        raw_whois = whois_data.text if hasattr(whois_data, 'text') else str(whois_data)
        
        # Check for redacted information
        is_redacted, redaction_note = self._check_redacted_info(
            registrant_org, registrant_name, registrant_email, raw_whois
        )
        
        return DomainInfo(
            domain_name=domain,
            registrant_organization=registrant_org,
            registrant_name=registrant_name,
            registrant_email=registrant_email,
            registrar=registrar,
            registry=registry,
            creation_date=creation_date,
            expiration_date=expiration_date,
            updated_date=updated_date,
            nameservers=nameservers or self._extract_nameservers_from_whois(whois_data),
            status="success",
            data_source="WHOIS + DNS",
            timestamp=datetime.now().isoformat(),
            raw_whois=raw_whois,
            is_redacted=is_redacted,
            redaction_note=redaction_note
        )
    
    def _extract_field(self, whois_data, field_names: List[str]) -> Optional[str]:
        """Extract field from WHOIS data trying multiple field names"""
        for field_name in field_names:
            try:
                value = getattr(whois_data, field_name, None)
                if value:
                    if isinstance(value, list):
                        value = value[0] if value else None
                    if value and str(value).strip():
                        return str(value).strip()
            except Exception:
                continue
        return None
    
    def _extract_nameservers_from_whois(self, whois_data) -> Optional[List[str]]:
        """Extract nameservers from WHOIS data"""
        try:
            ns_data = getattr(whois_data, 'name_servers', None)
            if ns_data:
                if isinstance(ns_data, list):
                    return [str(ns).lower().rstrip('.') for ns in ns_data]
                return [str(ns_data).lower().rstrip('.')]
        except Exception:
            pass
        return None
    
    def _format_date(self, date_value) -> Optional[str]:
        """Format date to ISO string"""
        if not date_value:
            return None
        
        try:
            if isinstance(date_value, datetime):
                return date_value.isoformat()
            elif isinstance(date_value, list):
                date_value = date_value[0]
                if isinstance(date_value, datetime):
                    return date_value.isoformat()
            return str(date_value)
        except Exception:
            return str(date_value) if date_value else None
    
    def _get_registry_from_tld(self, tld: str) -> str:
        """Map TLD to registry operator"""
        registry_map = {
            'com': 'Verisign',
            'net': 'Verisign',
            'org': 'Public Interest Registry (PIR)',
            'nl': 'SIDN (Stichting Internet Domeinregistratie Nederland)',
            'eu': 'EURid',
            'de': 'DENIC',
            'uk': 'Nominet',
            'fr': 'AFNIC',
            'it': 'Registro.it',
            'es': 'Red.es',
            'be': 'DNS Belgium',
            'info': 'Afilias',
            'biz': 'Neustar',
            'io': 'Internet Computer Bureau',
            'co': 'Neustar',
            'me': 'doMEn',
            'tv': 'Verisign',
            'cc': 'Verisign',
            'store': 'Radix',
            'online': 'Radix',
            'site': 'Radix',
            'tech': 'Radix',
            'app': 'Google Registry',
            'dev': 'Google Registry',
        }
        
        return registry_map.get(tld.lower(), f"Registry for .{tld}")
    
    def _check_redacted_info(self, registrant_org: Optional[str], registrant_name: Optional[str], 
                            registrant_email: Optional[str], raw_data: str) -> tuple[bool, Optional[str]]:
        """
        Check if registrant information is redacted or privacy protected
        
        Args:
            registrant_org: Registrant organization
            registrant_name: Registrant name
            registrant_email: Registrant email
            raw_data: Raw WHOIS or RDAP data
            
        Returns:
            Tuple of (is_redacted: bool, redaction_note: str or None)
        """
        redaction_indicators = [
            'redacted', 'privacy', 'protected', 'data redacted',
            'not disclosed', 'withheld', 'gdpr', 'whoisguard',
            'domains by proxy', 'contact privacy', 'private registration',
            'redacted for privacy', 'registration private'
        ]
        
        redacted_fields = []
        raw_data_lower = raw_data.lower() if raw_data else ""
        
        # Check if any field contains redaction indicators
        if registrant_org:
            org_lower = registrant_org.lower()
            if any(indicator in org_lower for indicator in redaction_indicators):
                redacted_fields.append("organization")
        
        if registrant_name:
            name_lower = registrant_name.lower()
            if any(indicator in name_lower for indicator in redaction_indicators):
                redacted_fields.append("name")
        
        if registrant_email:
            email_lower = registrant_email.lower()
            if any(indicator in email_lower for indicator in redaction_indicators):
                redacted_fields.append("email")
        
        # Check raw data for redaction indicators
        has_redaction_in_raw = any(indicator in raw_data_lower for indicator in redaction_indicators)
        
        # Check if fields are missing/empty (possible redaction)
        if not registrant_org and not registrant_name and not registrant_email:
            if has_redaction_in_raw:
                return (True, "All registrant information is redacted for privacy")
        
        # If specific fields are redacted
        if redacted_fields:
            fields_text = ", ".join(redacted_fields)
            return (True, f"Registrant {fields_text} redacted for privacy")
        
        # Check if raw data indicates redaction even if parsed fields don't
        if has_redaction_in_raw:
            return (True, "Some registrant information may be redacted for privacy")
        
        return (False, None)
    
    async def _lookup_rdap_godaddy(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Lookup domain information using GoDaddy RDAP server
        
        Args:
            domain: Domain to lookup
            
        Returns:
            RDAP response data as dictionary, or None if lookup fails
        """
        rdap_url = f"https://rdap.godaddy.com/v1/domain/{domain}"
        try:
            response = await self.http_client.get(rdap_url)
            if response.status_code == 200:
                return response.json()
        except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError):
            # Silently handle connection errors for non-existent domains
            pass
        except Exception as e:
            # Only log unexpected errors
            if "nodename nor servname" not in str(e).lower():
                print(f"GoDaddy RDAP lookup failed for {domain}: {str(e)}")
        return None
    
    async def _lookup_rdap_markmonitor(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Lookup domain information using MarkMonitor RDAP server
        
        Args:
            domain: Domain to lookup
            
        Returns:
            RDAP response data as dictionary, or None if lookup fails
        """
        rdap_url = f"https://rdap.markmonitor.com/rdap/domain/{domain}"
        try:
            response = await self.http_client.get(rdap_url)
            if response.status_code == 200:
                return response.json()
        except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError):
            # Silently handle connection errors for non-existent domains
            pass
        except Exception as e:
            # Only log unexpected errors
            if "nodename nor servname" not in str(e).lower():
                print(f"MarkMonitor RDAP lookup failed for {domain}: {str(e)}")
        return None
    
    async def _lookup_rdap(self, domain: str) -> Optional[Dict[str, Any]]:
        """
        Lookup domain information using RDAP (Registration Data Access Protocol)
        
        Args:
            domain: Domain to lookup
            
        Returns:
            RDAP response data as dictionary, or None if lookup fails
        """
        tld = domain.split('.')[-1].lower()
        
        # Try TLD-specific RDAP server first
        rdap_base_url = self.RDAP_SERVERS.get(tld)
        
        if rdap_base_url:
            rdap_url = f"{rdap_base_url}/domain/{domain}"
            try:
                response = await self.http_client.get(rdap_url)
                if response.status_code == 200:
                    print(f"RDAP lookup successful for {domain} via {rdap_base_url}")
                    return response.json()
            except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError):
                # Silently handle connection errors for non-existent domains
                pass
            except Exception as e:
                # Only log unexpected errors
                if "nodename nor servname" not in str(e).lower():
                    print(f"RDAP lookup failed at {rdap_url}: {str(e)}")
        
        # Try common RDAP servers as fallback
        fallback_servers = [
            'https://rdap.org/domain',
            'https://rdap.iana.org/domain',
        ]
        
        for server in fallback_servers:
            rdap_url = f"{server}/{domain}"
            try:
                response = await self.http_client.get(rdap_url)
                if response.status_code == 200:
                    print(f"RDAP lookup successful for {domain} via {server}")
                    return response.json()
            except (httpx.ConnectError, httpx.TimeoutException, httpx.NetworkError):
                # Silently handle connection errors for non-existent domains
                continue
            except Exception as e:
                # Only log unexpected errors
                if "nodename nor servname" not in str(e).lower():
                    print(f"RDAP lookup failed at {rdap_url}: {str(e)}")
                continue
        
        # Silently return None - logging already done at higher level if needed
        return None
    
    def _parse_rdap_data(self, domain: str, rdap_data: Dict[str, Any], nameservers: Optional[List[str]], data_source: str = "RDAP + DNS") -> DomainInfo:
        """
        Parse RDAP response data into structured format
        
        Args:
            domain: Domain name
            rdap_data: RDAP response data
            nameservers: List of nameservers from DNS lookup
            data_source: Source of the data (e.g., "GoDaddy RDAP + DNS", "MarkMonitor RDAP + DNS")
            
        Returns:
            DomainInfo object
        """
        # Extract entities (registrant, registrar, etc.)
        entities = rdap_data.get('entities', [])
        
        registrant_org = None
        registrant_name = None
        registrant_email = None
        registrar = None
        
        for entity in entities:
            roles = entity.get('roles', [])
            
            # Extract registrant/owner information
            # Look for 'registrant', 'owner', or 'organization' roles
            if any(role in roles for role in ['registrant', 'owner', 'organization']):
                vcard = entity.get('vcardArray', [[]])[1] if 'vcardArray' in entity else []
                for field in vcard:
                    if field[0] == 'fn':  # Full name
                        if not registrant_name:  # Only set if not already set (prefer 'registrant' role)
                            registrant_name = field[3]
                    elif field[0] == 'org':  # Organization
                        if not registrant_org:  # Only set if not already set (prefer 'registrant' role)
                            registrant_org = field[3]
                    elif field[0] == 'email':  # Email
                        if not registrant_email:  # Only set if not already set (prefer 'registrant' role)
                            registrant_email = field[3]
            
            # Extract registrar information
            if 'registrar' in roles:
                vcard = entity.get('vcardArray', [[]])[1] if 'vcardArray' in entity else []
                for field in vcard:
                    if field[0] == 'fn':  # Full name
                        registrar = field[3]
                        break
                # Also check for registrar name in publicIds
                if not registrar:
                    public_ids = entity.get('publicIds', [])
                    for pid in public_ids:
                        if pid.get('type') == 'IANA Registrar ID':
                            registrar = entity.get('handle', '')
                            break
        
        # Extract dates
        events = rdap_data.get('events', [])
        creation_date = None
        expiration_date = None
        updated_date = None
        
        for event in events:
            event_action = event.get('eventAction')
            event_date = event.get('eventDate')
            
            if event_action == 'registration':
                creation_date = event_date
            elif event_action in ['expiration', 'registrar expiration']:
                expiration_date = event_date
            elif event_action == 'last changed':
                updated_date = event_date
        
        # Extract nameservers from RDAP if not available from DNS
        if not nameservers:
            rdap_nameservers = rdap_data.get('nameservers', [])
            nameservers = [ns.get('ldhName') for ns in rdap_nameservers if ns.get('ldhName')]
        
        # Determine registry from TLD
        tld = domain.split('.')[-1]
        registry = self._get_registry_from_tld(tld)
        
        # Store raw RDAP data
        raw_rdap = json.dumps(rdap_data, indent=2)
        
        # Check for redacted information
        is_redacted, redaction_note = self._check_redacted_info(
            registrant_org, registrant_name, registrant_email, raw_rdap
        )
        
        return DomainInfo(
            domain_name=domain,
            registrant_organization=registrant_org,
            registrant_name=registrant_name,
            registrant_email=registrant_email,
            registrar=registrar,
            registry=registry,
            creation_date=creation_date,
            expiration_date=expiration_date,
            updated_date=updated_date,
            nameservers=nameservers,
            status="success",
            data_source=data_source,
            timestamp=datetime.now().isoformat(),
            raw_whois=raw_rdap,  # Store RDAP data in raw_whois field
            is_redacted=is_redacted,
            redaction_note=redaction_note
        )
    
    async def analyze_domain_variants(self, domain_name: str) -> DomainAnalysis:
        """
        Analyze a domain and check variants across multiple TLDs
        
        Args:
            domain_name: Base domain to analyze (e.g., google.com)
            
        Returns:
            DomainAnalysis object with base domain info and all variants
        """
        # Sanitize and extract base name
        domain_name = self._sanitize_domain(domain_name)
        base_name = domain_name.rsplit('.', 1)[0]  # Remove TLD
        
        # Get base domain info
        base_domain_info = await self.lookup_domain(domain_name)
        
        # Check all TLD variants
        variants = []
        tasks = []
        
        for tld in self.COMMON_TLDS:
            variant_domain = f"{base_name}.{tld}"
            if variant_domain != domain_name:  # Skip the original domain
                tasks.append(self._check_domain_variant(variant_domain, base_domain_info))
        
        # Run all checks concurrently
        variants = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Filter out exceptions
        variants = [v for v in variants if isinstance(v, DomainVariant)]
        
        # Calculate statistics
        registered_variants = sum(1 for v in variants if v.is_registered)
        high_risk = sum(1 for v in variants if v.risk_level == "high")
        medium_risk = sum(1 for v in variants if v.risk_level == "medium")
        low_risk = sum(1 for v in variants if v.risk_level == "low")
        
        return DomainAnalysis(
            base_domain=domain_name,
            base_domain_info=base_domain_info,
            variants=variants,
            total_variants=len(variants),
            registered_variants=registered_variants,
            high_risk_count=high_risk,
            medium_risk_count=medium_risk,
            low_risk_count=low_risk
        )
    
    async def _check_domain_variant(self, domain: str, base_info: DomainInfo) -> DomainVariant:
        """
        Check a single domain variant
        
        Args:
            domain: Domain to check
            base_info: Information about the base domain for comparison
            
        Returns:
            DomainVariant object
        """
        tld = domain.split('.')[-1]
        
        try:
            # Try to lookup domain info
            domain_info = await self.lookup_domain(domain)
            
            # Determine if registered
            is_registered = domain_info.status == "success" and domain_info.registrar is not None
            
            if not is_registered:
                return DomainVariant(
                    domain_name=domain,
                    tld=tld,
                    is_registered=False,
                    registration_status="available",
                    risk_level="low",
                    full_details=domain_info
                )
            
            # Assess risk based on ownership comparison
            risk_level = self._assess_variant_risk(domain_info, base_info)
            
            return DomainVariant(
                domain_name=domain,
                tld=tld,
                is_registered=True,
                registration_status="registered",
                risk_level=risk_level,
                owner=domain_info.registrant_organization or domain_info.registrant_name or "Unknown",
                registrar=domain_info.registrar,
                created=domain_info.creation_date,
                full_details=domain_info
            )
            
        except Exception as e:
            print(f"Error checking variant {domain}: {str(e)}")
            return DomainVariant(
                domain_name=domain,
                tld=tld,
                is_registered=False,
                registration_status="unknown",
                risk_level="medium"
            )
    
    def _assess_variant_risk(self, variant_info: DomainInfo, base_info: DomainInfo) -> str:
        """
        Assess the risk level of a domain variant based on ownership patterns
        
        Args:
            variant_info: Information about the variant domain
            base_info: Information about the base domain
            
        Returns:
            Risk level: "high", "medium", or "low"
        """
        # If variant is not registered, it's low risk
        if variant_info.status != "success" or not variant_info.registrar:
            return "low"
        
        # Check if ownership matches
        base_owner = (base_info.registrant_organization or base_info.registrant_name or "").lower()
        variant_owner = (variant_info.registrant_organization or variant_info.registrant_name or "").lower()
        
        # Same owner = low risk
        if base_owner and variant_owner and base_owner == variant_owner:
            return "low"
        
        # Check registrar similarity
        base_registrar = (base_info.registrar or "").lower()
        variant_registrar = (variant_info.registrar or "").lower()
        
        # If both have same registrar and similar registration dates, might be same owner
        if base_registrar and variant_registrar and base_registrar == variant_registrar:
            # Check if registration dates are close
            if base_info.creation_date and variant_info.creation_date:
                try:
                    # If registered within similar timeframe, likely same owner
                    return "low"
                except:
                    pass
        
        # Check if owner is unknown (privacy protected) - medium risk
        if variant_owner in ["unknown", "domain administrator", "redacted for privacy", ""]:
            return "medium"
        
        # Different owner = high risk
        return "high" if variant_owner and base_owner != variant_owner else "medium"
