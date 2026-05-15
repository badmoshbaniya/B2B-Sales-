import httpx
import xml.etree.ElementTree as ET

TALLY_URL = "http://localhost:9000"

async def send_to_tally(xml_data: str) -> str:
    """Send XML request to Tally and return response."""
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(TALLY_URL, data=xml_data, timeout=10.0)
            return response.text
        except httpx.RequestError as e:
            print(f"Error communicating with Tally: {e}")
            return ""

def fetch_customers_xml() -> str:
    """Generates XML to export Sundry Debtors from Tally."""
    return """<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Export Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <EXPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Outstandings</REPORTNAME>
        <STATICVARIABLES>
          <SVEXPORTFORMAT>$$SysName:XML</SVEXPORTFORMAT>
          <GROUPNAME>Sundry Debtors</GROUPNAME>
        </STATICVARIABLES>
      </REQUESTDESC>
    </EXPORTDATA>
  </BODY>
</ENVELOPE>"""

def parse_customers_response(xml_string: str) -> list:
    """Parses Tally XML response for customers and outstanding balances."""
    customers = []
    if not xml_string:
        return customers
    try:
        root = ET.fromstring(xml_string)
        # Simplified parsing logic for standard Tally Outstandings XML
        # Usually contains details under <LEDGER> or <BILL> elements. We'll extract ledger names and closing balances.
        for ledger in root.findall('.//LEDGER'):
            name = ledger.find('NAME')
            balance_elem = ledger.find('CLOSINGBALANCE')
            if name is not None and name.text:
                balance = 0.0
                if balance_elem is not None and balance_elem.text:
                    try:
                        # Balances might have 'Dr' or 'Cr' appended or be negative
                        bal_str = balance_elem.text.replace('Dr', '').replace('Cr', '').strip()
                        balance = abs(float(bal_str))
                    except ValueError:
                        pass
                customers.append({"name": name.text, "balance": balance})
    except ET.ParseError:
        pass
    return customers

def calculate_taxes_and_roundoff(base_amount: float, tax_rate: float = 18.0) -> dict:
    """Calculates CGST, SGST and round off values."""
    cgst = base_amount * (tax_rate / 2 / 100)
    sgst = base_amount * (tax_rate / 2 / 100)
    total = base_amount + cgst + sgst
    rounded_total = round(total)
    round_off = rounded_total - total
    return {
        "cgst": round(cgst, 2),
        "sgst": round(sgst, 2),
        "round_off": round(round_off, 2),
        "total": rounded_total
    }

import xml.sax.saxutils as saxutils

def push_sales_voucher_xml(customer_name: str, date_str: str, items: list) -> str:
    """
    Generates a Sales Voucher XML.
    items is a list of dicts: {"name": str, "rate": float, "qty": float, "tax_rate": float}
    """
    customer_name = saxutils.escape(customer_name)
    total_base = sum(item['rate'] * item['qty'] for item in items)
    tax_info = calculate_taxes_and_roundoff(total_base)

    xml_data = f"""<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Import Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <IMPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Vouchers</REPORTNAME>
      </REQUESTDESC>
      <REQUESTDATA>
        <TALLYMESSAGE>
          <VOUCHER VCHTYPE="Sales" ACTION="Create">
            <DATE>{date_str}</DATE>
            <VOUCHERTYPENAME>Sales</VOUCHERTYPENAME>
            <PARTYLEDGERNAME>{customer_name}</PARTYLEDGERNAME>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>{customer_name}</LEDGERNAME>
              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
              <AMOUNT>-{tax_info['total']}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>Sales Account</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{total_base}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>CGST</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{tax_info['cgst']}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>SGST</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{tax_info['sgst']}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>Round Off</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{tax_info['round_off']}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
          </VOUCHER>
        </TALLYMESSAGE>
      </REQUESTDATA>
    </IMPORTDATA>
  </BODY>
</ENVELOPE>"""
    return xml_data

def push_receipt_voucher_xml(customer_name: str, date_str: str, amount: float, mode: str) -> str:
    """
    Generates a Receipt Voucher XML for Cash/Bank payments.
    mode should typically be a ledger name like "Cash" or "HDFC Bank".
    """
    customer_name = saxutils.escape(customer_name)
    mode = saxutils.escape(mode)
    xml_data = f"""<ENVELOPE>
  <HEADER>
    <TALLYREQUEST>Import Data</TALLYREQUEST>
  </HEADER>
  <BODY>
    <IMPORTDATA>
      <REQUESTDESC>
        <REPORTNAME>Vouchers</REPORTNAME>
      </REQUESTDESC>
      <REQUESTDATA>
        <TALLYMESSAGE>
          <VOUCHER VCHTYPE="Receipt" ACTION="Create">
            <DATE>{date_str}</DATE>
            <VOUCHERTYPENAME>Receipt</VOUCHERTYPENAME>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>{mode}</LEDGERNAME>
              <ISDEEMEDPOSITIVE>Yes</ISDEEMEDPOSITIVE>
              <AMOUNT>-{amount}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
            <ALLLEDGERENTRIES.LIST>
              <LEDGERNAME>{customer_name}</LEDGERNAME>
              <ISDEEMEDPOSITIVE>No</ISDEEMEDPOSITIVE>
              <AMOUNT>{amount}</AMOUNT>
            </ALLLEDGERENTRIES.LIST>
          </VOUCHER>
        </TALLYMESSAGE>
      </REQUESTDATA>
    </IMPORTDATA>
  </BODY>
</ENVELOPE>"""
    return xml_data
