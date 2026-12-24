================================================================================
AARPO INJECTION FUND - ABOUT THIS PROGRAM
AARPOTECH - December 23, 2026
================================================================================

WHAT THIS PROGRAM IS

The AARPO Injection Fund is a small desktop program built by AARPOTECH.
It is a panel and controller, written in house in Python, that works
together with a free, license-checked mining engine to mine Monero on a
computer's ordinary processor. Monero was chosen because its mining is
designed for ordinary CPUs; Bitcoin mining, by contrast, is dominated
by specialized warehouse hardware, and this program does not claim to
mine Bitcoin directly. Earnings from the pool are paid in Monero to the
owner's own wallet. A separate, guided part of the panel describes how
an owner may, in their own accounts, exchange Monero for Bitcoin and
send it to their own Cash App or PayPal.

This program runs only on a machine whose owner chose to install it.
It has no hidden mode and no remote mode, and it mines on no machine
other than the one it was installed on by that machine's owner.

Honest scale, stated plainly: one home machine earns on the order of
cents per day before electricity costs, and at Michigan residential
power rates a machine that would otherwise be off can cost more in
electricity than it earns. The panel shows the pool's and the engine's
real figures, or a dash where a figure is not available. No figure is
estimated on the panel and presented as real.

THE PRINTED SPLIT

The division of mining time and earnings is printed on the program's
Settings screen and on its invitation text, in these plain words:

  Of every 100 minutes your machine mines:
  - 99 minutes mine to your own wallet.
  - 1 minute mines to the AARPO Injection Fund - the fund's 1% cut.
  - The engine's makers take their own built-in 1% of mining time,
    on all minutes.
  Of everything your machine earns: about 98% is yours, about 1%
  goes to the fund, about 1% goes to the engine's makers.
  Total taken: about 2%. Every slice is named here.
  Nothing stacks silently.

In other words: the owner keeps about 98 percent, the fund receives
about 1 percent, and the engine's makers receive about 1 percent.
The fund's share is one minute in every hundred, and the controller's
data log records each change of direction. If no fund address has been
provided on a machine, the fund's share is not active, and the panel
states that.

THE WINDOW TREE

The panel follows a windows-and-menus layout. The first screen is an
index, and each function lives in its own window, with its own graph
and its own green-to-yellow-to-red load meter. Only the open window
runs live.

  INDEX - the menu of the program's places, and a card stating the deal
  MINER - with windows named Hashrate, Engine, and Threads
  POOL - with windows named Connection and Earnings
  WALLET - with windows named Address and Safety
  PAYOUT - with windows named Cash App Road, PayPal Road, and Swap Road
  INVITE - the window where an invitation cookie is prepared
  LOG - with windows named Data Log and Session
  SETTINGS - with windows named Engine, Sound, Updates, and Licenses

Sounds accompany presses in the panel, and a background ambience sits
behind its own switch, in keeping with the house style for AARPOTECH
programs. The program is intended to work on phones, Windows, and
Linux, with honest reduced function where a device cannot offer a
feature, rather than a button that does nothing.

THE INVITATION COOKIE

The fund spreads by invitation. An invitation cookie is a small text
file that describes the offer in plain words: what the program is,
what running it does, that it costs electricity, where the coin goes,
the printed split above, and that it can be stopped at any time by
closing it. Opening an invitation only displays the offer. Joining is
the receiving machine owner's own act, on their own machine. The
invitation does not install anything by itself.

THE WALLET

No wallet and no keys are included in this package. A wallet is
created locally, on the owner's own machine, the first time the
program is used there, by wallet code written in house and checked
against published test vectors. The keys are stored in a single
owner-only file on that machine and are not part of any package,
repository, or message. Test wallets used while building this program
were labeled as test wallets, stayed on the build bench, and are not
included in the distributed package.

DISTRIBUTION AND UPDATES

The program is distributed as a small initial package. Its engine
layer is kept in AARPOTECH's own private repository for this program
and is described by a manifest listing each piece and its checksum.
Update pieces are transferred in small chunks of about one megabyte,
at a deliberately unhurried pace, and each piece's checksum is
compared as it arrives; a piece that does not match is not used.
Assembly happens in layers, and temporary staging material is removed
as each layer is completed. An install-time meter reads the transfer
band itself, measuring in both directions.

THE ENGINE AND ITS LICENSE

The mining engine included with this program is XMRig, version
6.27.0, free software under the GNU General Public License, version 3.
Its license text and source notice are included in this package.
AARPOTECH's own code in this package is covered by the AARPOTECH
license included alongside it. Each part keeps its own license.

THE FINAL PLACEMENT SET

The Captain's final placement ruling for the invitation, recorded
December 23, 2026, describes where the invitation is offered:

  1. The Captain's own installation comes first, on his own machine.
  2. The fund's home is in the Essence Browser, AARPOTECH's browser.
  3. The invitation is offered on Instagram.
  4. The invitation is offered on the Aarpotech1 Facebook Page;
     in the Captain's words, the Page carries it.
  eBay is not part of the placement set.

No placement is performed by this document or by the program itself;
the texts prepared for those places are informational copy kept in a
separate file in this package.

A FIRST INSTALLATION, DESCRIBED

For the owner's own first installation, the sequence is described in
full in a companion document in this package. In summary, the small
initial package is obtained from the house repository, the engine
layer is fetched from that same repository and verified piece by
piece, and the first time the program is used on that machine a
wallet is created locally on that machine. The public address of the
Captain's wallet, once he has created it on his own machine, is the
address a joining machine's one-minute-in-a-hundred share is sent to.
A public address is safe to share; the keys are not, and they never
leave the machine where the wallet was created.

REMAINING OWNER STEPS

After the build described in the build report, the steps that remain
belong to the owner: creating his real wallet on his own machine at
first installation, keeping a paper copy of its address and keys,
providing the fund's public address so the fund's share can be
activated on joining machines, and deciding when and where to place
the invitation.

- AARPOTECH
================================================================================


THE CAPTAIN'S COMPILED NOTES
----------------------------
The Captain's own notes for this build — compiled and edited
from the note papers in this folder — stand in COMPILED-NOTES.txt,
distributed with her papers under the house Notes Law
(December 23, 2026).

=====================================================================
TESTERS WANTED — THE AARPO INJECTION FUND
=====================================================================
The Captain is asking for testers, and for design help, to bring
her up to par.

What to test: the panel and controller; the first-run wallet road on your own machine (your keys never leave it); and the update road's good-package leg.

How to report: open an Issue on her GitHub repo and say what you
pressed, what happened, and your device and browser. Design help
is welcome by the same road.

THE CAPTAIN'S PROMISE: testers and design helpers whose work lands
in the build will be mentioned in the final build for their
attributes — your name in her credits, for what you gave.



FCC NOTICE — RECEIVE-ONLY SOFTWARE. This program is software only. It
contains no radio transmitter and no radio receiver, it emits no
radio-frequency energy, and it is not a radio frequency device under
47 CFR 2.801 or 47 CFR Part 15; no FCC equipment authorization is required
for this software, none is held for it, and AARPOTECH claims no FCC
certification, approval, or endorsement for it. The program reads data
published for the public (such as USGS and NASA feeds) and plays, by link,
the streams that licensed stations publish for the public, over your own
device's internet connection; the stations — not this program — hold the
FCC licenses for their transmissions. Any radio hardware you use with this
program (your telephone, or a receiver or antenna you supply) is the
equipment of its own manufacturer, which is responsible for that hardware's
compliance with Part 15 of the FCC Rules; the maker of this software is not
the manufacturer of your hardware. Operation of any radio frequency device
is subject to the condition that it must not cause harmful interference
(47 CFR 15.5). This software is not designed or marketed to receive
cellular telephone frequencies, and it must not be used to intercept
private communications (47 CFR 15.9 and 15.121; 18 U.S.C. 2511;
47 U.S.C. 605).

AARPOTECH · SEAL OF INTEGRITY — True words in the papers. Honest counts
on the bench. Nothing forced on anybody.
We will not be compromised.
