# Sample Voice Commands

Sample shopkeeper commands for testing. Grouped by intent. Hindi is written in Devanagari and Hinglish in Roman letters.

Note: the current backend detects intent from English keywords only, so Hindi and Hinglish commands may return UNKNOWN until multilingual support is added. Record real results in test_results.md.

## SALE

| ID | Language | Command | Expected intent | Expected details |
|----|----------|---------|-----------------|------------------|
| VC-01 | English | Sell 2 kg rice to Rahul | SALE | customer Rahul, product rice, quantity 2 kg |
| VC-02 | English | Sell 3 packets of Maggi | SALE | product Maggi, quantity 3, no customer |
| VC-03 | English | Sold 1 litre oil to Priya on credit | SALE | customer Priya, product oil, quantity 1 litre, credit (udhaar) |
| VC-04 | Hindi | राहुल को 2 किलो चावल दे दो | SALE | customer Rahul, product rice, quantity 2 kg |
| VC-05 | Hindi | प्रिया को 1 पैकेट चीनी बेच दो | SALE | customer Priya, product sugar, quantity 1 packet |
| VC-06 | Hinglish | Rahul ko 2 kg rice de do | SALE | customer Rahul, product rice, quantity 2 kg |
| VC-07 | Hinglish | Sunita ko 5 packet Maggi udhaar mein do | SALE | customer Sunita, product Maggi, quantity 5, credit |
| VC-08 | Hinglish | 1 litre tel bech diya Amit ko | SALE | customer Amit, product oil, quantity 1 litre |

## PAYMENT

| ID | Language | Command | Expected intent | Expected details |
|----|----------|---------|-----------------|------------------|
| VC-09 | English | Rahul paid 100 rupees | PAYMENT | customer Rahul, amount 100 |
| VC-10 | English | Received 250 rupees from Priya | PAYMENT | customer Priya, amount 250 |
| VC-11 | English | Sunita cleared her udhaar of 500 rupees | PAYMENT | customer Sunita, amount 500 |
| VC-12 | Hindi | राहुल ने 100 रुपये दिए | PAYMENT | customer Rahul, amount 100 |
| VC-13 | Hindi | प्रिया से 250 रुपये मिले | PAYMENT | customer Priya, amount 250 |
| VC-14 | Hinglish | Rahul ne 100 rupaye diye | PAYMENT | customer Rahul, amount 100 |
| VC-15 | Hinglish | Sunita ne 500 rupaye jama kar diye | PAYMENT | customer Sunita, amount 500 |

## RESTOCK

| ID | Language | Command | Expected intent | Expected details |
|----|----------|---------|-----------------|------------------|
| VC-16 | English | Add 5 packets of Maggi to stock | RESTOCK | product Maggi, quantity 5 (unit cost missing) |
| VC-17 | English | Received 20 kg rice from the supplier at 40 rupees per kg | RESTOCK | product rice, quantity 20, unit cost 40 |
| VC-18 | English | Restock 10 bottles of oil, cost 90 each | RESTOCK | product oil, quantity 10, unit cost 90 |
| VC-19 | Hindi | आज 5 पैकेट मैगी स्टॉक में जोड़ो | RESTOCK | product Maggi, quantity 5 (unit cost missing) |
| VC-20 | Hindi | सप्लायर से 20 किलो चावल आया, 40 रुपये किलो | RESTOCK | product rice, quantity 20, unit cost 40 |
| VC-21 | Hinglish | Aaj 5 packet Maggi stock mein add karo | RESTOCK | product Maggi, quantity 5 (unit cost missing) |
| VC-22 | Hinglish | 10 bottle tel aaya hai, 90 rupaye per bottle | RESTOCK | product oil, quantity 10, unit cost 90 |

## QUERY

| ID | Language | Command | Expected intent | Expected details |
|----|----------|---------|-----------------|------------------|
| VC-23 | English | How much does Rahul owe? | QUERY | customer balance for Rahul |
| VC-24 | English | How much sugar is left in stock? | QUERY | stock of sugar |
| VC-25 | English | Show today's sales | QUERY | sales or transaction history |
| VC-26 | Hindi | राहुल पर कितना उधार है? | QUERY | customer balance for Rahul |
| VC-27 | Hindi | चीनी का स्टॉक कितना बचा है? | QUERY | stock of sugar |
| VC-28 | Hinglish | Rahul ka kitna udhaar baaki hai? | QUERY | customer balance for Rahul |
| VC-29 | Hinglish | Mujhe sugar ka current stock batao | QUERY | stock of sugar |

## Ambiguous or incomplete

| ID | Language | Command | Expected intent | Expected behaviour |
|----|----------|---------|-----------------|--------------------|
| VC-30 | English | Sell rice | SALE | quantity missing, should be reported |
| VC-31 | English | Rahul paid | PAYMENT | amount missing, should be reported |
| VC-32 | English | Add stock | RESTOCK | product and quantity missing |
| VC-33 | Hinglish | Rahul ko kuch saman de do | SALE | product unclear |
| VC-34 | Hinglish | Paisa mil gaya | PAYMENT | customer and amount unclear |
| VC-35 | Hinglish | Sugar 10 | unclear | could be sale or restock, should not guess |
| VC-36 | Hindi | उसने आधा पैसा दे दिया | PAYMENT | customer and amount unclear |
| VC-37 | English | Tell me a joke | UNKNOWN | not a business command |