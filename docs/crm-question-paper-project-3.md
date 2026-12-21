# CRM module · Project question paper

---

## Project 3

### Quotations

For: Salespeople and the sales director · project-3  

#### The brief

Acme Furniture sends customers price offers (quotations). Salespeople mark a deal Won as soon as the customer sounds happy, but many never buy, and prices are changed after the customer has seen them. Large offers go out without the director knowing. The director wants a deal to be Won only when the customer accepts a quotation, wants to approve the large ones, and wants to see what was really sold this month.

#### Your task

Build a quotation tool for Acme Furniture, with an API, a database and a simple screen.

#### What they ask for

01 Record: a deal has a customer, a salesperson and an expected amount. A quotation for a deal lists products from a price list, with quantities, and shows the total.
   *For example: Mr Hasan wants a sofa set for about ৳ 80,000. One sofa ৳ 60,000 and two cushions ৳ 1,500 each: total ৳ 63,000.*
02 Check: a quantity is at least 1, and a quotation keeps the price it was made with, even if the price list changes later.
   *For example: The sofa goes up to ৳ 65,000 next week; Mr Hasan's quotation still says ৳ 60,000.*
03 Flow: a quotation is Draft, then Sent, then Accepted, Rejected or Expired. A sent quotation cannot be changed; make a new version instead.
   *For example: Mr Hasan finds it too costly, so version 2 with a smaller sofa is made for ৳ 48,000.*
04 Find: list deals by stage and by customer, and see every version of a deal's quotations.
   *For example: Mr Hasan's deal shows version 1 (Rejected) and version 2 (Sent).*
05 Access: a salesperson works only on their own deals. A quotation above ৳ 1,00,000 needs the director's approval before it can be sent.
   *For example: A ৳ 1,20,000 dining set waits for the director; the salesperson cannot send it yet.*
06 Time: a sent quotation is valid for 15 days. After that it is Expired and cannot be accepted.
   *For example: Sent on 1 Dec, Mr Hasan tries to accept on 17 Dec: refused, Expired.*
07 Numbers: the director sees the deals won this month, their total, and how many sent quotations were accepted.
   *For example: December: 7 deals won, ৳ 4,20,000, 7 of 18 quotations accepted.*
08 History: accepting a quotation makes the deal Won and cancels its other quotations, all at once or not at all. A deal is never marked Won by hand; Lost with a reason is allowed. Every change is kept with who and when.
   *For example: Mr Hasan accepts version 2. The deal is Won and version 1 is cancelled.*

#### Not in scope

Invoices, payments, delivery, stock, discounts, taxes.

Read the detailed spec: file:///Users/bs01616/app/docker/www/bs23/lnd-gh-actions-checker/docs/read.html?doc=modules-crm-projects-project-3-brief
