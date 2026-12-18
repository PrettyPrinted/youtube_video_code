import asyncio
import os
from skyvern import Skyvern
import wget
import csv

async def main():
    skyvern = Skyvern(api_key=os.environ.get("SKYVERN_API_KEY"))
    result = await skyvern.run_workflow(workflow_id="WORKFLOW_ID", wait_for_completion=True)

    print(result.output)
    for file in result.downloaded_files:
        wget.download(file.url)

    with open("invoices.csv", "w") as f:
        writer = csv.DictWriter(f, fieldnames=["billing_period", "service", "amount"])
        writer.writeheader()
        for item in result.output["download_invoices_and_extract_breakdown_output"]["invoices"]:
            writer.writerow({"billing_period": item["billing_period"],"service": "aws", "amount": item["invoice_total_usd"]})
            
        

asyncio.run(main())
