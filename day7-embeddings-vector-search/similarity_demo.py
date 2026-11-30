from sentence_transformers import SentenceTransformer, util

model = SentenceTransformer("all-MiniLM-L6-v2")
a = model.encode("How do I reset my password?")
b = model.encode("I forgot my login")
c = model.encode("What is the delivery time?")

print("password vs forgot login:", round(util.cos_sim(a, b).item(), 3))
print("password vs delivery time:", round(util.cos_sim(a, c).item(), 3))