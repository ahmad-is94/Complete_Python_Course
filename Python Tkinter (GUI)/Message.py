from tkinter import *

top = Tk()
top.geometry("100x100")
var = StringVar()
msg = Message(top, text="Welcome")

msg.pack()
top.mainloop()