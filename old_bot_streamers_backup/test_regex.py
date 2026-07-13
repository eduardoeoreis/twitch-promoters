import re

text = """
Siga as redes sociais:
Instagram: @gaules
Twitter: twitter.com/gaules
Discord: discord.gg/gaules
Discord: discord.com/invite/gaules
Discord tag: gau#1234
Tiktok: https://tiktok.com/@gaules
Email: contato@gaules.tv
Linktree: linktr.ee/gaules
"""

def extract_contacts(text):
    if not text:
        return "Nenhum"
        
    contacts = []
    
    # 1. Emails
    emails = re.findall(r'[\w\.-]+@[\w\.-]+\.\w+', text)
    if emails:
        valid_emails = [e for e in set(emails) if not e.endswith(('.png', '.jpg', '.jpeg', '.gif'))]
        if valid_emails:
            contacts.append(f"Email: {', '.join(valid_emails)}")
            
    # 2. Links específicos
    links = []
    
    # Discord
    discord = re.findall(r'(?:discord\.gg/|discord\.com/invite/)([a-zA-Z0-9-]+)', text, re.IGNORECASE)
    if discord:
        links.append(f"Discord: discord.gg/{discord[0]}")
    
    # Instagram
    insta = re.findall(r'(?:instagram\.com/)([a-zA-Z0-9_\.]+)', text, re.IGNORECASE)
    if insta:
        links.append(f"Insta: @{insta[0]}")
        
    # Twitter
    twitter = re.findall(r'(?:twitter\.com/|x\.com/)([a-zA-Z0-9_]+)', text, re.IGNORECASE)
    if twitter:
        links.append(f"Twitter: @{twitter[0]}")
        
    # Linktree / Sites
    sites = re.findall(r'(?:linktr\.ee/|beacons\.ai/)([a-zA-Z0-9_\.]+)', text, re.IGNORECASE)
    if sites:
        links.append(f"Site: {sites[0]}")
        
    if links:
        contacts.append(" | ".join(links))
        
    # Se ainda n achar nada, fallback
    if not contacts:
        redes = []
        text_lower = text.lower()
        if 'instagram' in text_lower or 'insta ' in text_lower or 'ig:' in text_lower:
            redes.append("Insta")
        if 'twitter' in text_lower or ' x ' in text_lower:
            redes.append("Twitter/X")
        if 'telegram' in text_lower or 't.me/' in text_lower:
            redes.append("Telegram")
        if 'discord' in text_lower or 'dc:' in text_lower:
            redes.append("Discord")
            
        if redes:
            contacts.append(f"Redes citadas: {', '.join(redes)}")
            
    if contacts:
        return " | ".join(contacts)
    return "Nenhum link/contato encontrado"

print(extract_contacts(text))
