============================================================
   __  __  ___  _   _ _  __     ______ _____ ___   ___  _     ____
  |  \/  |/ _ \| \ | | |/ /____|  ____|  ___/ _ \ / _ \| |   / ___|
  | |\/| | | | |  \| | ' /|_  /| |__  | |_ | | | | | | | |   \___ \
  | |  | | |_| | |\  | . \ / / |  __| |  _|| |_| | |_| | |___ ___) |
  |_|  |_|\___/|_| \_|_|\_\/___||_|    |_|   \___/ \___/|_____|____/

                  F R E E   F I R E   T O O L S
                 personal site  .  hosted on Railway
============================================================

  .  *   .    o      .   *        .      o    .    *   .
      .      (  (  (   BLACK HOLE   )  )  )     .
   o     .   *    ' . : ACCESS LOCKED : . '   *      o
  .    *   .      o     .    *     .     o      .    *

------------------------------------------------------------
 WHAT YOU GET
------------------------------------------------------------
  (o)  Intro screen + private access-key login
  (o)  Dashboard with three tools
  (o)  PLAYER INFO ..... enter a UID, see level, EXP, likes,
                         ranks, bio, guild and pet
  (o)  GUILD GLORY ..... pick 4 or 8 bots, region, guild ID,
                         press START. Live log below
  (o)  GLORY APK ....... tap the logo to download the app

------------------------------------------------------------
 DEPLOY IN 5 STEPS
------------------------------------------------------------
  [1]  Create a NEW private GitHub repo (e.g. MONK-FF-Tools).
       Upload everything INSIDE this folder to the repo root
       (Dockerfile, server.py, web/, bot/ ...), not the folder.

  [2]  Railway -> New Project -> Deploy from GitHub repo.

  [3]  Service -> Variables:
         AUTH_TOKEN      your private access key (min 8 chars)
         ADMIN_PASSWORD  a different password

  [4]  Service -> Settings -> Volumes -> mount path:  /data
       (keeps accounts.json and other data after redeploys)

  [5]  Service -> Settings -> Networking -> Generate Domain.
       Open the link and enter your AUTH_TOKEN to unlock.

------------------------------------------------------------
 PAGES
------------------------------------------------------------
   /            intro + access key
   /home        dashboard
   /info        player info
   /glory       bot control panel (START / STOP / live log)
   /terminal    hidden raw terminal, only if the bot asks
                something the panel cannot answer

------------------------------------------------------------
 GOOD TO KNOW
------------------------------------------------------------
  *  After a Railway redeploy the bot stops. Press START again.
  *  Never put AUTH_TOKEN inside any file of the repo.
     Keep it only in Railway Variables.
  *  Keep the repo PRIVATE.
  *  Open README.html in a browser for the glowing version.

                    -- MONKz . personal use --
