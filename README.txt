================================================================================
AARPO INJECTION FUND - README
The miner IS the fund. AARPOTECH, Dec 23, 2026.
================================================================================

WHAT IS IN THIS PACKAGE
--------------------------------------------------------------------------------
  fund.py ................ the controller (house code, Python stdlib only)
  fund_wallet.py ......... local Monero wallet generation (house crypto code)
  house_updater.py ....... the house updater (micro-install update road)
  panel/index.html ....... her panel - every function her own window
  DESIGN.txt ............. the design record, with sources and honest numbers
  LICENSE-AARPOTECH.txt .. our license (our code)
  licenses-XMRig-GPLv3.txt  the engine's license (XMRig, GPLv3)
  invite-template.txt .... the invitation cookie, un-minted
  invite-SAMPLE.cookie ... one minted sample, labeled SAMPLE
  FIRST-INSTALL.txt ...... the Captain's own first install, the paved road
  essence-home/ .......... her home panel for the Essence Browser + how
                           she plugs in (placement on the Captain's word)
  landing/index.html ..... the cookie landing page - the deal in plain
                           words, the link that goes out to the world
  placement-copy.txt ..... ready-to-place copy blocks (Facebook,
                           Instagram, eBay - eBay's link check flagged,
                           nothing placed)
  engine/xmrig ........... the engine binary (XMRig 6.27.0, GPLv3)
  update/manifest.json ... the house update manifest (chunks + hashes)
  fund-data/ ............. EMPTY in this package on purpose: your wallet is
                           generated here, on your machine, at first run.
                           NO wallet and NO keys ship in this package, ever.

HOW SHE RUNS (OWNER'S MACHINE)
--------------------------------------------------------------------------------
  1. Fetch the engine layer from the house (or use the engine in this
     package):        python3 house_updater.py
  2. Start her:        python3 fund.py
     - First run generates YOUR wallet locally into fund-data/ (owner-only
       permissions) and prints the address. Back that file up on paper.
     - She starts the engine against MoneroOcean and serves her panel at
       http://127.0.0.1:8737/ (this machine only).
  3. Stop her: Ctrl+C. She stops completely. Nothing runs behind your back.

HER WINDOWS (INDEX -> MENUS -> SUB-MENUS -> EACH FUNCTION HER OWN WINDOW)
--------------------------------------------------------------------------------
  INDEX
  |- MINER ..... Hashrate / Engine / Threads
  |- POOL ...... Connection / Earnings
  |- WALLET .... Address / Safety
  |- PAYOUT .... Cash App Road / PayPal Road / Swap Road
  |- INVITE .... Mint an invitation cookie
  |- LOG ....... Data Log / Session
  '- SETTINGS .. Engine / Sound / Updates / Licenses

THE MODEL AND THE SPLIT (THE CAPTAIN'S RULING, DEC 23, 2026)
--------------------------------------------------------------------------------
Machines mine to their OWNER'S OWN wallet. The fund takes a 1% cut -
1 minute in every 100 mines to the fund's wallet - implemented in the
controller as a named, logged time-slice. The engine (XMRig) separately
takes its own built-in 1% for its makers. Printed on the cookie and
the Settings screen, in plain words: of everything a machine earns,
about 98% is the owner's, about 1% goes to the fund, about 1% goes to
the engine's makers - total taken about 2%, every slice named.

THE HONEST NUMBERS (SHORT FORM - FULL RECORD IN DESIGN.txt)
--------------------------------------------------------------------------------
One mid desktop earns roughly $0.21-0.24/day GROSS (estimate, Dec 23, 2026)
and burns roughly $0.48/day in added Michigan electricity - a small net
loss on power alone unless the machine was already on. First pool payout
(0.003 XMR) after roughly 5 days of 24/7 mining on one desktop; first
dollar in Cash App about a week. A phone earns effectively nothing.
She is real, and she is small, and her panel says so.

REMAINING OWNER STEPS (ONLY THE OWNER CAN DO THESE)
--------------------------------------------------------------------------------
  - Your real wallet is made on YOUR machine at first run. The bench build
    used a labeled TEST wallet that ships nowhere.
  - At payout time, YOU enter a fresh Cash App Bitcoin deposit address
    (Cash App changes it after every deposit - never store one) or take a
    fresh PayPal Receive address, in your own accounts, by your own hand.
  - The swap (Monero -> Bitcoin) is yours to carry, in your own accounts,
    following the guided steps on her Payout screen - flags included.

================================================================================
