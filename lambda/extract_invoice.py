import boto3
import json
import datetime

# Initialize AWS services
sns = boto3.client('sns')
# Replace with your SNS topic ARN
TOPIC_ARN = "arn:aws:sns:us-west-2:123456789012:InvoiceNotifications"

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('Invoices')


def lambda_handler(event, context):
    # 1. Get details from S3 event
    record = event['Records'][0]
    bucket = record['s3']['bucket']['name']
    document = record['s3']['object']['key']
    size = record['s3']['object'].get('size', 0)

    # 2. Extract invoice ID from filename (before .pdf)
    invoice_id = document.split('/')[-1].split('.')[0]  # filename without path or extension
    invoice_id = invoice_id.replace("invoice", "").replace("_", "").upper()

    # 3. Store metadata in DynamoDB
    table.put_item(
        Item={
            'InvoiceID': invoice_id or "Unknown",
            'OriginalFile': document,
            'FileSize': int(size) if size else 0,
            'Bucket': bucket,
            'ProcessedAt': str(datetime.datetime.now())
        }
    )

    # 4. Send SNS Notification (INSIDE the handler)
    try:
        sns.publish(
            TopicArn=TOPIC_ARN,
            Subject="Invoice Processed",
            Message=(f"Invoice {invoice_id} has been uploaded and processed successfully.\n"
                     f"File: {document}\n"
                     f"Bucket: {bucket}")
        )
    except Exception as e:
        # Log but do not fail the Lambda if SNS fails
        print("SNS publish failed:", e)

    return {
        'statusCode': 200,
        'body': json.dumps("Invoice metadata processed and SNS notification sent!")
    }
