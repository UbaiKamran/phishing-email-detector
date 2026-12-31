// Example emails for the page. Companies are invented, and .example addresses can never be real websites.
const SAMPLES = [
  {name: "Bank warning", sender: "Northgate Bank <alerts@northgate-secure.example>", subject: "Urgent: your account has been suspended",
   body: "Dear customer,\n\nWe detected unusual activity on your account. Verify your password within 24 hours or your account will be closed.\n\nwww.northgatebank.example [http://203.0.113.25/login]\n\nSecurity Department"},
  {name: "Team meeting", sender: "Ali Raza <ali.raza@student.example>", subject: "Project meeting on Thursday",
   body: "Hi Sara,\n\nCan we move our project meeting to Thursday at 3 pm? I have put the draft report in the shared folder:\nhttps://drive.google.com/drive/folders/project\n\nThanks,\nAli"},
  {name: "Shared notes", sender: "Hamza Tariq <hamza@classmates.example>", subject: "Notes from the lecture",
   body: "Hi,\n\nHere are the notes from the lecture on Monday, and the slides we talked about for the project. Let me know if anything is missing.\n\nhttps://bit.ly/lecture-notes\n\nThanks,\nHamza"},
  {name: "Parcel fee", sender: "DHL Delivery <parcel@dhl-redelivery.example>", subject: "Your parcel is waiting",
   body: "Your parcel could not be delivered because of an unpaid fee of $1.99. Pay now to receive your parcel tomorrow.\n\nhttps://dhl-redelivery.example/pay"}
];
const QUIZ = [
  {phish: true, sender: "IT Help Desk <helpdesk@campus-support.example>", subject: "Your mailbox is almost full",
   body: "Dear user,\n\nYour mailbox has reached 98% of its limit. Click below and confirm your username and password to keep receiving messages.\n\nhttps://campus-support.example/upgrade\n\nIT Help Desk",
   tell: "It asks you to confirm your password through a link. A real help desk never needs your password."},
  {phish: false, sender: "City Library <notices@citylibrary.example>", subject: "Books due on Friday",
   body: "Hello Ayesha,\n\nTwo books on your card are due back on Friday: \"Clean Code\" and \"Python Crash Course\". You can return them at the front desk or renew them at the library.\n\nCity Library",
   tell: "It names the exact books, asks for nothing private and does not rush you."},
  {phish: true, sender: "Dr. Samuel Obi <samuel.obi.private@mailbox.example>", subject: "Confidential business proposal",
   body: "Dear friend,\n\nI am the lawyer of a late client who left the sum of $8,500,000 in a bank here. I seek your assistance to transfer this fund into your account. You will receive 30% for your help. Please reply with your full name and bank details.\n\nDr. Samuel Obi",
   tell: "A stranger offers a fortune and wants your bank details. This is advance-fee fraud, one of the oldest email scams."},
  {phish: false, sender: "Northgate Bank <no-reply@northgatebank.example>", subject: "Your password was changed",
   body: "Hello,\n\nThe password for your account was changed today. If you made this change, no action is needed.\n\nIf you did not, call the number on the back of your card.",
   tell: "There is no link and no request for details. It sends you to a phone number you already have, which is what a careful bank does."},
  {phish: true, sender: "Bilal Ahmed, Director <bilal.ahmed.director@freemail.example>", subject: "Quick favour",
   body: "Hi,\n\nAre you at your desk? I am in a meeting and cannot talk. I need you to buy five gift cards for a client this afternoon. Send me photos of the codes and I will pay you back tonight.\n\nBilal",
   tell: "It poses as your boss, avoids a phone call and wants gift card codes. The address is a free mailbox, not the company's."},
  {phish: false, sender: "Maryam Noor <maryam.noor@designclub.example>", subject: "Poster for the science fair",
   body: "Hi all,\n\nI finished the first version of the poster for the science fair. Please look at the colours and the title before our meeting on Wednesday. Bilal, could you check the dates?\n\nThanks,\nMaryam",
   tell: "Ordinary teamwork: names you would know, a clear topic, and no links, money or pressure."},
  {phish: true, sender: "Streamly Billing <billing@streamly-renew.example>", subject: "Payment failed: update your card today",
   body: "Dear customer,\n\nWe could not process your last payment. Your membership will be cancelled today unless you update your billing information.\n\nUpdate now: http://streamly-renew.example/billing",
   tell: "It sets a same-day deadline and sends you to a look-alike address to type in your card number."},
  {phish: false, sender: "Greenline Trains <tickets@greenline.example>", subject: "Your ticket for Saturday",
   body: "Hello Usman,\n\nThank you for your booking. Your train leaves Lahore at 08:15 on Saturday and arrives in Islamabad at 12:40. Seat 14, coach C. Please bring a photo ID.\n\nHave a good trip,\nGreenline Trains",
   tell: "It confirms something you bought, with exact details, and asks you to do nothing online."}
];
