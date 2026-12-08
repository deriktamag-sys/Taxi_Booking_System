import tkinter as tk
from PIL import Image, ImageTk

root = tk.Tk()
root.title("Text Booking System")
root.geometry("1600x900")
root.resizable(False,False)

background = Image.open("images/background.png")
background = background.resize((1600,900))
background_image = ImageTk.PhotoImage(background)
background_label = tk.Label(
    root,
    image = background_image
)
background_label.place(x =0,y=0,width=1600, height=900)

#login Card
login_frame = tk.Frame(
    root,
    bg = "white",
    width = 500,
    height =500
)
login_frame.place(x=900,y=120)

login_frame.pack_propagate(False)

user_icon = tk.Canvas(
    login_frame,
    bg="white"
)
user_icon.create_oval(
    10,10,110,100,
    fill = "#FFCE1B",
    outline =""
)
user_icon.pack(pady=(30,5))



root.mainloop() #runs the application