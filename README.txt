MONKz FF TOOLS - personal site (Railway)

DEPLOY (naya Railway project, nayi GitHub repo e.g. MONK-FF-Tools, Private)
1. Is folder ke SAARE files repo ke root me daalo (Dockerfile, server.py, web/, bot/ ...).
2. Railway -> New Project -> Deploy from GitHub repo.
3. Variables:  AUTH_TOKEN = tumhara owner key (min 8 chars)   |   ADMIN_PASSWORD = alag password
4. Settings -> Volumes -> mount path /data
5. Settings -> Networking -> Generate Domain.

SITE
- /            intro + access key login (AUTH_TOKEN hi key hai)
- /home        dashboard: Player Info, Guild Glory Bot (terminal), Glory APK (MediaFire)
- /info        UID se player info (m1nxvip API, server se call hoti hai)
- /glory       button panel: 4/8 bots, region, guild ID, START/STOP + live log
- /terminal    (hidden) purana raw terminal, agar bot kuch aur poochhe
