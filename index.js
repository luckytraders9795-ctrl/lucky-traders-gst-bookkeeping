
const express = require("express");
const app = express();

app.use(express.json());

const VERIFY_TOKEN = "LuckyTraders2026";

app.get("/", (req, res) => {
  res.send("Lucky Traders GST WhatsApp Bookkeeping Bot is Running!");
});

app.get("/health", (req, res) => {
  res.json({ status: "OK" });
});

// Meta WhatsApp webhook verification
app.get("/webhook", (req, res) => {
  const mode = req.query["hub.mode"];
  const token = req.query["hub.verify_token"];
  const challenge = req.query["hub.challenge"];

  if (mode === "subscribe" && token === VERIFY_TOKEN) {
    return res.status(200).send(challenge);
  }

  return res.sendStatus(403);
});

// Receive WhatsApp messages
app.post("/webhook", (req, res) => {
  console.log("WhatsApp webhook event:", JSON.stringify(req.body));
  res.sendStatus(200);
});

const PORT = process.env.PORT || 3000;

app.listen(PORT, () => {
  console.log(`Server running on port ${PORT}`);
});
