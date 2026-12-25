"""Pixel lettering and inventory widgets for GestureCam."""
import tkinter as tk

BG, CARD, INK, MUTED = "#14112b", "#241d44", "#fff5e3", "#c5b9e7"
MINT, BUTTON, DARK = "#71f5c3", "#453675", "#100c23"
GOLD, LILAC, PINK = "#ffda7b", "#b99aff", "#ff83ac"
FONT = "Consolas"
# Five-bit rows for the block type used in the game headings.
GLYPHS = {
"A":[14,17,17,31,17,17,17],"B":[30,17,17,30,17,17,30],
"C":[15,16,16,16,16,16,15],"D":[30,17,17,17,17,17,30],
"E":[31,16,16,30,16,16,31],"F":[31,16,16,30,16,16,16],
"G":[15,16,16,23,17,17,15],"H":[17,17,17,31,17,17,17],
"I":[31,4,4,4,4,4,31],"J":[7,2,2,2,2,18,12],
"K":[17,18,20,24,20,18,17],"L":[16,16,16,16,16,16,31],
"M":[17,27,21,21,17,17,17],"N":[17,25,25,21,19,19,17],
"O":[14,17,17,17,17,17,14],"P":[30,17,17,30,16,16,16],
"Q":[14,17,17,17,21,18,13],"R":[30,17,17,30,20,18,17],
"S":[15,16,16,14,1,1,30],"T":[31,4,4,4,4,4,4],
"U":[17,17,17,17,17,17,14],"V":[17,17,17,17,17,10,4],
"W":[17,17,17,21,21,21,10],"X":[17,17,10,4,10,17,17],
"Y":[17,17,10,4,4,4,4],"Z":[31,1,2,4,8,16,31],
" ":[0]*7,"*":[4,4,14,31,14,4,4],">":[16,24,28,30,28,24,16],
}


def lettering(c, text, x, y, s, color=INK, shadow=True):
    for dy in ([s, 0] if shadow else [0]):
        for i, ch in enumerate(text):
            fill = DARK if dy else (color[i] if isinstance(color, list) else color)
            for row, bits in enumerate(GLYPHS[ch]):
                for col in range(5):
                    if bits & (16 >> col):
                        a, b = x+(i*6+col)*s, y+row*s+dy
                        c.create_rectangle(a, b, a+s, b+s, fill=fill, width=0)


def logo(parent):
    c = tk.Canvas(parent, width=326, height=44, bg=BG, highlightthickness=0)
    c.pack(side="left")
    for j, line in enumerate(["000011110000","011111111110","122222222221","123331111121",
                              "122214444411","122141551141","122141511141","122141111141",
                              "122214444411","011111111110"]):
        for i, pixel in enumerate(line):
            if pixel != "0":
                c.create_rectangle(i*4, 2+j*4, i*4+4, 6+j*4, width=0,
                                   fill=[BG,LILAC,BUTTON,PINK,DARK,MINT][int(pixel)])
    lettering(c, "GESTURECAM", 62, 6, 4, [INK]*7+[MINT]*3)


def title(parent, text):
    c = tk.Canvas(parent, height=29, width=218, bg=CARD, highlightthickness=0)
    c.pack(anchor="w", padx=14, pady=(13, 0))
    lettering(c, "*", 0, 4, 2, GOLD)
    lettering(c, text, 21, 4, 2, INK)


def button(parent, text, command, primary=False):
    b = tk.Button(parent, text=text, command=command, cursor="hand2",
                  bg=MINT if primary else BUTTON, fg=DARK if primary else INK,
                  activebackground=GOLD, activeforeground=DARK, relief="raised",
                  disabledforeground="#b4a4d4", borderwidth=3, highlightthickness=0,
                  padx=10, pady=6, font=(FONT, 11, "bold"))
    return b


class Inventory(tk.Canvas):
    def __init__(self, parent, callback):
        super().__init__(parent, bg=CARD, highlightthickness=0, width=1, height=1,
                         takefocus=True, cursor="hand2")
        self.callback = callback
        self.names = []
        self.index = 0
        self.bind("<Configure>", lambda e: self.draw())
        self.bind("<Button-1>", lambda e: self.select(int(self.canvasy(e.y)//48)))
        self.bind("<MouseWheel>", lambda e: self.yview_scroll(-1 if e.delta>0 else 1, "units"))
        self.bind("<Up>", lambda e: self.select(self.index-1))
        self.bind("<Down>", lambda e: self.select(self.index+1))
        self.config(yscrollincrement=24)

    def set_items(self, names, icons, index):
        self.names, self.icons, self.index = names, icons, index
        self.yview_moveto(0)
        self.draw()
        self.select(index)

    def select(self, index):
        if 0 <= index < len(self.names):
            self.index = index
            self.focus_set()
            top, height = self.canvasy(0), self.winfo_height()
            if index*48 < top or (index+1)*48 > top+height:
                self.yview_moveto(index/len(self.names))
            self.draw()
            self.callback()

    def draw(self):
        self.delete("all")
        w = self.winfo_width()
        self.config(scrollregion=(0, 0, w, 48*len(self.names)))
        for i, name in enumerate(self.names):
            y = i*48
            active = i == self.index
            self.create_rectangle(1,y+2,w-2,y+45,fill=BUTTON if active else "#1a1535",
                                  width=2,outline=MINT if active else "#3c3163")
            self.create_image(25, y+24, image=self.icons[i])
            self.create_text(51, y+24, anchor="w", fill=MINT if active else INK,
                             text=name if len(name)<17 else name[:15]+"..", font=(FONT, 11, "bold"))
            if active:
                lettering(self, ">", w-22, y+17, 2, MINT, False)
