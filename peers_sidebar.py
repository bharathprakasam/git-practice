"""ui/peers_sidebar.py - Fixed: Accept/Reject buttons on pending peer cards."""
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QFrame, QLineEdit, QMenu, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal
from ui.theme import (
    BG_VOID, BG_SURFACE, BG_CARD, BG_ELEVATED,
    CYAN, CYAN_DIM, CYAN_GLOW, MAGENTA, GREEN, RED, YELLOW,
    TEXT_BRIGHT, TEXT_PRI, TEXT_SEC, TEXT_DIM,
    BORDER_SUB, BORDER_MID, FONT_MONO
)

GRADS = [(CYAN_DIM,MAGENTA),("#00b8a5","#0288d1"),(MAGENTA,"#7b1fa2"),
         ("#00897b","#00acc1"),("#5e35b1","#1e88e5")]
STATUS_RING = {"trusted":GREEN,"online":GREEN,"pending":YELLOW,
               "blocked":RED,"discovered":CYAN,"offline":"transparent"}


class PeerCard(QFrame):
    chat_requested    = pyqtSignal(str)
    connect_requested = pyqtSignal(str, str, int)
    info_requested    = pyqtSignal(str)
    # ── NEW: approval signals ─────────────────────────────────────────────
    approve_requested = pyqtSignal(str)   # peer_id → call node.approve_connection
    reject_requested  = pyqtSignal(str)   # peer_id → call node.reject_connection

    def __init__(self, peer: dict, connected: bool = False,
                 has_pending_request: bool = False, parent=None):
        super().__init__(parent)
        self.peer_id             = peer.get("peer_id","")
        self._peer               = peer
        self._connected          = connected
        self._has_pending_request = has_pending_request  # inbound request awaiting approval
        self._build()

    def _build(self):
        status = self._peer.get("status","discovered")
        conn   = self._connected
        ring   = STATUS_RING.get("online" if conn else status,"transparent")
        name   = self._peer.get("name","Unknown")
        fp     = self._peer.get("fingerprint","")
        ip     = self._peer.get("last_ip","")
        port   = self._peer.get("last_port",47778)

        # Pending inbound: taller card to fit approve/reject row
        card_height = 110 if self._has_pending_request else 76
        self.setObjectName("peer_card")
        self.setFixedHeight(card_height)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setStyleSheet(f"""
            QFrame#peer_card{{background:{BG_CARD};border:1px solid {BORDER_SUB};
                border-left:3px solid {ring if ring!='transparent' else BORDER_SUB};
                border-radius:10px;margin:3px 6px;}}
            QFrame#peer_card:hover{{background:{BG_ELEVATED};border-left-color:{CYAN};border-color:{BORDER_MID};}}
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(10,8,10,8)
        outer.setSpacing(6)

        # ── Top row: avatar + info + action buttons ───────────────────────
        top = QHBoxLayout(); top.setSpacing(10)

        # Avatar
        av = QLabel(name[0].upper() if name else "?")
        av.setFixedSize(40,40); av.setAlignment(Qt.AlignmentFlag.AlignCenter)
        g1,g2 = GRADS[abs(hash(self.peer_id))%5]
        av.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {g1},stop:1 {g2});"
            f"color:white;font-weight:800;font-size:15px;border-radius:20px;border:2px solid {ring};"
        )
        top.addWidget(av)

        # Info column
        info = QVBoxLayout(); info.setSpacing(3)
        nr = QHBoxLayout(); nr.setSpacing(6)

        nl = QLabel(name[:18]+("…" if len(name)>18 else ""))
        nl.setStyleSheet(f"color:{TEXT_BRIGHT};font-size:13px;font-weight:700;")
        nr.addWidget(nl)

        # Status badge
        if conn:               bt,bb,bf = "ONLINE",  "rgba(0,230,118,0.15)", GREEN
        elif self._has_pending_request:
                               bt,bb,bf = "APPROVE?","rgba(255,215,64,0.2)",  YELLOW
        elif status=="pending": bt,bb,bf = "PENDING","rgba(255,215,64,0.15)", YELLOW
        elif status=="blocked": bt,bb,bf = "BLOCKED","rgba(255,82,82,0.15)",  RED
        else:                   bt,bb,bf = status.upper()[:8], BG_ELEVATED,   TEXT_DIM

        badge = QLabel(bt)
        badge.setStyleSheet(
            f"background:{bb};color:{bf};font-size:8px;font-weight:700;"
            f"letter-spacing:1px;padding:2px 6px;border-radius:8px;border:1px solid {bf};"
        )
        nr.addWidget(badge); nr.addStretch(); info.addLayout(nr)

        if fp:
            fl = QLabel(f"◈  {fp[:23]}…")
            fl.setStyleSheet(f"color:{MAGENTA};font-family:{FONT_MONO};font-size:9px;")
            info.addWidget(fl)
        if ip:
            il2 = QLabel(f"⊹  {ip}")
            il2.setStyleSheet(f"color:{TEXT_DIM};font-size:9px;font-family:monospace;")
            info.addWidget(il2)

        top.addLayout(info); top.addStretch()

        # Action buttons (right side)
        bc = QVBoxLayout(); bc.setSpacing(4)
        if conn:
            cb = QPushButton("💬"); cb.setObjectName("btn_icon"); cb.setFixedSize(30,30)
            cb.setToolTip("Open chat")
            cb.clicked.connect(lambda: self.chat_requested.emit(self.peer_id))
            bc.addWidget(cb)
        elif ip and status != "blocked" and not self._has_pending_request:
            xb = QPushButton("⚡"); xb.setObjectName("btn_ghost"); xb.setFixedSize(30,30)
            xb.setToolTip("Connect")
            xb.clicked.connect(lambda: self.connect_requested.emit(self.peer_id, ip, port))
            bc.addWidget(xb)

        mb = QPushButton("⋯"); mb.setObjectName("btn_icon"); mb.setFixedSize(30,30)
        mb.clicked.connect(lambda: self.info_requested.emit(self.peer_id))
        bc.addWidget(mb)
        top.addLayout(bc)

        outer.addLayout(top)

        # ── Approve / Reject row (only for inbound pending requests) ──────
        if self._has_pending_request:
            ar_row = QHBoxLayout(); ar_row.setSpacing(6)

            warn = QLabel("⚡ Incoming connection request")
            warn.setStyleSheet(f"color:{YELLOW};font-size:9px;font-weight:600;")
            ar_row.addWidget(warn); ar_row.addStretch()

            reject_btn = QPushButton("✕  Reject")
            reject_btn.setFixedHeight(26)
            reject_btn.setStyleSheet(f"""
                QPushButton{{
                    background:rgba(255,82,82,0.15);
                    border:1px solid {RED};
                    color:{RED};
                    border-radius:6px;
                    font-size:10px;
                    font-weight:700;
                    padding:0 10px;
                }}
                QPushButton:hover{{background:rgba(255,82,82,0.3);}}
            """)
            reject_btn.clicked.connect(lambda: self.reject_requested.emit(self.peer_id))
            ar_row.addWidget(reject_btn)

            accept_btn = QPushButton("✓  Accept")
            accept_btn.setFixedHeight(26)
            accept_btn.setStyleSheet(f"""
                QPushButton{{
                    background:rgba(0,230,118,0.15);
                    border:1px solid {GREEN};
                    color:{GREEN};
                    border-radius:6px;
                    font-size:10px;
                    font-weight:700;
                    padding:0 10px;
                }}
                QPushButton:hover{{background:rgba(0,230,118,0.3);}}
            """)
            accept_btn.clicked.connect(lambda: self.approve_requested.emit(self.peer_id))
            ar_row.addWidget(accept_btn)

            outer.addLayout(ar_row)

    def mouseDoubleClickEvent(self, event):
        if self._connected:
            self.chat_requested.emit(self.peer_id)


class PeersSidebar(QWidget):
    chat_requested    = pyqtSignal(str)
    connect_requested = pyqtSignal(str, str, int)
    # ── NEW: wired to node.approve/reject ─────────────────────────────────
    approve_requested = pyqtSignal(str)
    reject_requested  = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self._peers: dict    = {}
        self._connected: set = set()
        self._pending: set   = set()   # peer_ids with inbound requests awaiting approval
        self._current_tab    = "All"
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)

        # Header
        hdr = QFrame(); hdr.setObjectName("sidebar_header")
        hl  = QHBoxLayout(hdr); hl.setContentsMargins(16,0,12,0)
        lo  = QLabel("◈"); lo.setStyleSheet(f"color:{CYAN};font-size:20px;font-weight:bold;")
        hl.addWidget(lo)
        tl  = QLabel("PEERS"); tl.setStyleSheet(f"color:{CYAN};font-size:13px;font-weight:700;letter-spacing:3px;")
        hl.addWidget(tl); hl.addStretch()
        self._count = QLabel("0")
        self._count.setStyleSheet(
            f"background:{CYAN_GLOW};color:{CYAN};font-size:10px;font-weight:700;"
            f"padding:2px 8px;border-radius:10px;border:1px solid rgba(0,255,231,0.2);"
        )
        hl.addWidget(self._count); layout.addWidget(hdr)

        # ── Pending requests banner (hidden when empty) ────────────────────
        self._pending_banner = QFrame()
        self._pending_banner.setStyleSheet(f"""
            QFrame{{
                background:rgba(255,215,64,0.12);
                border-bottom:1px solid rgba(255,215,64,0.4);
            }}
        """)
        pl = QHBoxLayout(self._pending_banner)
        pl.setContentsMargins(12,6,12,6)
        self._pending_lbl = QLabel("⚡  0 pending connection request(s) — scroll down to approve")
        self._pending_lbl.setStyleSheet(f"color:{YELLOW};font-size:10px;font-weight:600;")
        pl.addWidget(self._pending_lbl)
        self._pending_banner.hide()
        layout.addWidget(self._pending_banner)

        # Search
        sf = QFrame()
        sf.setStyleSheet(f"background:{BG_SURFACE};border-bottom:1px solid {BORDER_SUB};")
        sl = QHBoxLayout(sf); sl.setContentsMargins(10,8,10,8)
        self._search = QLineEdit()
        self._search.setPlaceholderText("  🔍  Filter peers…")
        self._search.textChanged.connect(self._filter)
        self._search.setStyleSheet(
            f"QLineEdit{{background:{BG_ELEVATED};border:1px solid {BORDER_SUB};"
            f"color:{TEXT_PRI};padding:7px 12px;border-radius:16px;font-size:12px;}}"
            f"QLineEdit:focus{{border-color:{CYAN};}}"
        )
        sl.addWidget(self._search); layout.addWidget(sf)

        # Filter tabs
        tf  = QFrame()
        tf.setStyleSheet(f"background:{BG_SURFACE};border-bottom:1px solid {BORDER_SUB};")
        tfl = QHBoxLayout(tf); tfl.setContentsMargins(8,5,8,5); tfl.setSpacing(4)
        self._tabs = {}
        for label in ["All","Online","Trusted","Pending"]:
            btn = QPushButton(label); btn.setCheckable(True); btn.setFixedHeight(26)
            btn.setStyleSheet(
                f"QPushButton{{background:transparent;border:1px solid {BORDER_SUB};"
                f"color:{TEXT_SEC};border-radius:13px;font-size:10px;padding:0 10px;font-weight:600;}}"
                f"QPushButton:checked{{background:{CYAN_GLOW};border-color:{CYAN};color:{CYAN};}}"
                f"QPushButton:hover:!checked{{background:{BG_ELEVATED};color:{TEXT_PRI};}}"
            )
            btn.clicked.connect(lambda _,l=label: self._filter_tab(l))
            self._tabs[label] = btn; tfl.addWidget(btn)
        self._tabs["All"].setChecked(True); layout.addWidget(tf)

        # Peer list scroll
        scroll = QScrollArea(); scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet(f"background:{BG_SURFACE};border:none;")
        self._lw = QWidget(); self._lw.setStyleSheet(f"background:{BG_SURFACE};")
        self._ll = QVBoxLayout(self._lw)
        self._ll.setContentsMargins(0,6,0,6); self._ll.setSpacing(0)
        self._ll.addStretch()
        scroll.setWidget(self._lw); layout.addWidget(scroll, stretch=1)

        # Footer — my identity
        idf = QFrame()
        idf.setStyleSheet(f"QFrame{{background:{BG_VOID};border-top:1px solid {BORDER_SUB};}}")
        idl = QVBoxLayout(idf); idl.setContentsMargins(14,10,14,10); idl.setSpacing(4)
        mr  = QHBoxLayout()
        mav = QLabel("◈"); mav.setFixedSize(32,32); mav.setAlignment(Qt.AlignmentFlag.AlignCenter)
        mav.setStyleSheet(
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:1,stop:0 {CYAN_DIM},stop:1 {MAGENTA});"
            f"color:{BG_VOID};font-weight:900;font-size:14px;border-radius:16px;"
        )
        mr.addWidget(mav)
        mi = QVBoxLayout(); mi.setSpacing(2)
        self._my_name = QLabel("MY DEVICE")
        self._my_name.setStyleSheet(f"color:{TEXT_BRIGHT};font-size:12px;font-weight:700;")
        self._my_fp = QLabel("")
        self._my_fp.setStyleSheet(f"color:{MAGENTA};font-family:{FONT_MONO};font-size:8px;")
        mi.addWidget(self._my_name); mi.addWidget(self._my_fp)
        mr.addLayout(mi); mr.addStretch()
        self._dot = QLabel("● ONLINE")
        self._dot.setStyleSheet(f"color:{GREEN};font-size:9px;font-weight:700;")
        mr.addWidget(self._dot); idl.addLayout(mr); layout.addWidget(idf)

    # ── Public API ────────────────────────────────────────────────────────────

    def set_my_identity(self, name, fingerprint, device_id):
        self._my_name.setText(name[:20])
        self._my_fp.setText(fingerprint[:32]+"…")
        self._my_fp.setToolTip(f"ID: {device_id}\nFP: {fingerprint}")

    def update_peers(self, peers, connected_ids):
        self._connected = set(connected_ids)
        self._peers = {}
        for p in peers:
            pid = p["peer_id"] if hasattr(p,"__getitem__") else p.get("peer_id")
            if pid:
                self._peers[pid] = dict(p) if hasattr(p,"keys") else p
        self._rebuild()

    def add_discovered_peer(self, info):
        pid = info.get("peer_id")
        if pid and pid not in self._peers:
            self._peers[pid] = info
            self._rebuild()

    def set_peer_connected(self, peer_id, connected):
        if connected:
            self._connected.add(peer_id)
            self._pending.discard(peer_id)   # no longer pending once connected
        else:
            self._connected.discard(peer_id)
        self._rebuild()

    def add_pending_request(self, peer_info: dict):
        """
        Called when an INBOUND connection request arrives.
        Shows Accept/Reject buttons directly on the peer card.
        """
        pid = peer_info.get("peer_id","")
        if not pid:
            return
        self._pending.add(pid)
        # Ensure peer is in our list
        if pid not in self._peers:
            self._peers[pid] = peer_info
        else:
            # Update with latest info (name, fingerprint, ip)
            self._peers[pid].update({k:v for k,v in peer_info.items()
                                     if v and k != "reader" and k != "writer"})
        self._rebuild()
        # Update banner
        self._update_pending_banner()

    def remove_pending_request(self, peer_id: str):
        """Called after approve or reject — removes the action buttons."""
        self._pending.discard(peer_id)
        self._rebuild()
        self._update_pending_banner()

    def _update_pending_banner(self):
        count = len(self._pending)
        if count > 0:
            self._pending_lbl.setText(
                f"⚡  {count} pending connection request(s) — scroll down to approve"
            )
            self._pending_banner.show()
        else:
            self._pending_banner.hide()

    # ── Internal ──────────────────────────────────────────────────────────────

    def _filter(self, text): self._rebuild(filter_text=text.lower())

    def _filter_tab(self, tab):
        self._current_tab = tab
        for l,b in self._tabs.items(): b.setChecked(l==tab)
        self._rebuild()

    def _rebuild(self, filter_text=""):
        # Clear all widgets except stretch
        while self._ll.count() > 1:
            item = self._ll.takeAt(0)
            if item.widget(): item.widget().deleteLater()

        filter_text = filter_text or self._search.text().lower()
        shown = 0

        # Sort: pending requests FIRST so they're visible immediately
        def sort_key(pid):
            if pid in self._pending: return 0
            if pid in self._connected: return 1
            return 2

        sorted_peers = sorted(self._peers.keys(), key=sort_key)

        for pid in sorted_peers:
            peer   = self._peers[pid]
            name   = peer.get("name","")
            status = peer.get("status","discovered")
            conn   = pid in self._connected
            is_pending_request = pid in self._pending

            # Tab filter
            if self._current_tab == "Online"  and not conn:           continue
            if self._current_tab == "Trusted" and status != "trusted":continue
            if self._current_tab == "Pending" and status != "pending" and not is_pending_request: continue

            # Text filter
            if filter_text and filter_text not in name.lower() and filter_text not in pid.lower():
                continue

            card = PeerCard(peer, conn, has_pending_request=is_pending_request)
            card.chat_requested.connect(self.chat_requested)
            card.connect_requested.connect(self.connect_requested)
            card.info_requested.connect(self._show_menu)

            # Wire approve/reject → sidebar signals → main_window → node
            card.approve_requested.connect(self._on_approve)
            card.reject_requested.connect(self._on_reject)

            self._ll.insertWidget(self._ll.count()-1, card)
            shown += 1

        self._count.setText(str(shown))

        if shown == 0:
            el = QLabel("No peers found\n\nDevices on your network\nappear here automatically")
            el.setAlignment(Qt.AlignmentFlag.AlignCenter)
            el.setStyleSheet(
                f"color:{TEXT_DIM};font-size:11px;padding:30px;line-height:1.8;"
            )
            self._ll.insertWidget(0, el)

    def _on_approve(self, peer_id: str):
        self.remove_pending_request(peer_id)
        self.approve_requested.emit(peer_id)

    def _on_reject(self, peer_id: str):
        self.remove_pending_request(peer_id)
        self.reject_requested.emit(peer_id)

    def _show_menu(self, peer_id):
        peer = self._peers.get(peer_id, {})
        menu = QMenu(self)
        menu.addAction(f"ID: {peer_id[:16]}…").setEnabled(False)
        menu.addSeparator()
        if peer_id in self._connected:
            menu.addAction("💬  Open Chat",
                           lambda: self.chat_requested.emit(peer_id))
        fp = peer.get("fingerprint","")
        if fp:
            menu.addAction("◈  Copy Fingerprint",
                           lambda: QApplication.clipboard().setText(fp))
        if peer_id in self._pending:
            menu.addSeparator()
            menu.addAction("✓  Approve Connection",
                           lambda: self._on_approve(peer_id))
            menu.addAction("✕  Reject Connection",
                           lambda: self._on_reject(peer_id))
        menu.exec(self.cursor().pos())
