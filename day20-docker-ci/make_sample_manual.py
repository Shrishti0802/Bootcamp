import textwrap
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# A fictional product, so the repo can include it and anyone can run the demo and the eval.
PAGES = [
    [("t", "AquaPro X200 Washing Machine - Owner's Manual (fictional sample document)"),
     ("h", "1. Specifications"),
     ("p", "Model: AquaPro X200. Rated wash capacity: 9 kg of dry laundry."),
     ("p", "Machine weight: 62 kg. Dimensions: 600 mm wide, 640 mm deep, 850 mm high."),
     ("p", "Maximum water temperature: 60 degrees Celsius. Supply water pressure: 30 to 800 kPa."),
     ("h", "2. Safety"),
     ("p", "Keep children away from the machine while it is running."),
     ("p", "Never open the door while the drum is turning. Unplug the machine before cleaning."),
     ("p", "Do not wash items that contain petrol, oil or other flammable liquids."),
     ("p", "Do not use the machine if the power cord is damaged."),
     ("h", "3. Installation"),
     ("p", "Place the machine on a flat, firm floor and adjust the four feet until it does not rock."),
     ("p", "Leave at least 5 cm of space behind the machine for the hoses."),
     ("p", "Remove the four transit bolts at the back before the first wash."),
     ("h", "4. Detergent"),
     ("p", "For a normal load use one scoop of 40 g of powder detergent. Use less for small loads."),
     ("p", "Liquid detergent goes in the left compartment and fabric softener in the right compartment."),
     ("p", "Too much detergent causes foam and can stop the spin cycle.")],
    [("h", "5. Wash programs"),
     ("p", "Cotton: for everyday clothes and towels. Synthetics: for shirts and lightly soiled clothes."),
     ("p", "Quick wash: up to 2 kg of lightly soiled clothes in 15 minutes."),
     ("p", "Delay start: the wash can be delayed by up to 24 hours in steps of 1 hour."),
     ("p", "Child lock: to switch on the child lock, hold the Start and Temp buttons together for 3 seconds."),
     ("h", "6. Care and maintenance"),
     ("p", "Clean the drain filter once a month. It is behind the small panel at the bottom left."),
     ("p", "Replace the inlet hoses every 4 years to avoid leaks."),
     ("p", "Wipe the door seal after each wash and leave the door open to dry the drum."),
     ("h", "7. Troubleshooting"),
     ("p", "Error E1: water is not entering. Check that the tap is open and the inlet filter is clean."),
     ("p", "Error E3: the drain pump is blocked. Clean the drain filter and restart the wash."),
     ("p", "Error E5: the load is unbalanced. Redistribute the clothes and press Start."),
     ("p", "The machine vibrates: check that the transit bolts are removed and the feet are adjusted."),
     ("h", "8. Warranty"),
     ("p", "The machine has a 2 year warranty. The motor has a 5 year warranty."),
     ("p", "Damage caused by misuse, or by repairs made by an unauthorised person, is not covered.")],
]

out = Path("sample_manuals") / "aquapro_x200_manual.pdf"
c = canvas.Canvas(str(out), pagesize=A4)
for page in PAGES:
    y = 800
    for kind, text in page:
        font, size = {"t": ("Helvetica-Bold", 13), "h": ("Helvetica-Bold", 11), "p": ("Helvetica", 10)}[kind]
        c.setFont(font, size)
        if kind == "h":
            y -= 8
        for line in textwrap.wrap(text, 92):
            c.drawString(40, y, line)
            y -= 15
    c.showPage()
c.save()
print("wrote", out)