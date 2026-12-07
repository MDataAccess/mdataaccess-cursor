# Buying intent: public evidence sample

Free reference data for agents deciding whether there is a real proposal opportunity. This is an offline fixture replay, not a response from the live `/lead` API. No wallet or payment is needed.

**Replay on December 7, 2026:** all 5 previously reviewed leads stayed research signals, all 3 open solicitations passed the evidence gate, a planned notice stayed a research signal, and an expired tender was marked closed. Five additional checks passed for missing evidence and the exact closing time. The examples were curated and the fields populated by hand. This validates the gate on these inputs, not automated search, extraction accuracy, or buyer fit.

## What an agent should require

1. An official notice explicitly inviting outside vendors, with a short supporting quote.
2. An official proposal channel, not a hiring form or a general contact address.
3. A deadline that is still in the future. Recheck the notice and any addenda/cancellation before acting.
4. A budget amount only when sourced. Distinguish a total program budget (including rebates, for example) from supplier compensation. Unknown is not zero.

`open_solicitation` means there is evidence a qualified vendor can submit. It does not mean the reader is eligible, that the opportunity matches a specific sales brief, or that a contract is assured. The three positives are separate procurement examples, not replacements for the original Dutch leads in the same industry or market. Confirm service, location and bidder eligibility separately. The statuses are point-in-time snapshots.

## Machine-readable sample

```json
{
  "as_of": "2026-12-07T10:47:09Z",
  "evaluation": "small, curated offline fixture replay; fields manually transcribed or summarized from linked notices; not automated extraction or live API output",
  "criteria": "RFP with source, quoted vendor request, permitted submission method, and future deadline. Budget is separate from openness; scope and bidder eligibility must be checked before acting.",
  "cases": [
    {
      "id": "reviewed-lead-1",
      "notice_type": "hiring",
      "note": "Hiring and SAP Business One are signals; no outside-vendor invitation was verified.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "reviewed-lead-2",
      "notice_type": "past_implementation",
      "note": "An old adjacent implementation and incumbent invoice processing do not establish current demand.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "reviewed-lead-3",
      "notice_type": "past_implementation",
      "note": "Evidence was a past implementation, not a current solicitation.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "reviewed-lead-4",
      "notice_type": "past_implementation",
      "note": "Evidence was a past implementation, not a current solicitation.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "reviewed-lead-5",
      "notice_type": "past_implementation",
      "note": "Evidence was a past implementation, not a current solicitation.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "ni-assembly-finance",
      "notice_type": "planned",
      "source_url": "https://niassembly.delta-esourcing.com/commonNoticeSearch/viewNotice.html?displayNoticeId=1081545145",
      "note": "Notice expressly says it is not a call for competition.",
      "expected": "research_signal",
      "actual": "research_signal"
    },
    {
      "id": "csir-sap",
      "notice_type": "rfp",
      "source_url": "https://www.etenders.gov.za/home/Download/?blobName=48767d71-98c4-4412-84ee-6b2c8c60c357.pdf&downloadedFileName=RFP+3789-03-12-2026+RFP+document.pdf#page=1",
      "request_quote": "SAP Business One Implementation and Upgrade",
      "submission_method": "CSIR Electronic Bid Submission Portal",
      "closes_at": "2026-12-03T16:30:00+02:00",
      "expected": "closed",
      "actual": "closed"
    },
    {
      "id": "lloydminster-erp",
      "notice_type": "rfp",
      "source_url": "https://lloydminster.bidsandtenders.ca/Module/Tenders/en/Tender/Detail/1b79e9e5-f0e9-47a0-be96-4bc305ac4719/",
      "request_quote": "soliciting Proposals from qualified Vendors",
      "submission_method": "Email submission as directed in bid documents; see the notice clarification of the hard-copy label.",
      "closes_at": "2027-01-14T14:00:00-06:00",
      "budget": null,
      "expected": "open_solicitation",
      "actual": "open_solicitation"
    },
    {
      "id": "fincorp-employee-relations",
      "notice_type": "rfp",
      "source_url": "https://esppra.co.sz/documents/tenders/Eswatini%20Development%20Finance%20Corporation%20_FINCORP_/tender_20261203_093621_d23124dc2c40e91b.pdf#page=3",
      "request_quote": "invites sealed proposals from eligible and suitably qualified service providers",
      "submission_method": "Hand delivery to head office reception or encrypted email per the proposal data sheet.",
      "closes_at": "2027-01-18T12:00:00+02:00",
      "budget": null,
      "note": "The notice confirms budget provision but gives no amount in the cited section.",
      "expected": "open_solicitation",
      "actual": "open_solicitation"
    },
    {
      "id": "svce-rebate-implementation",
      "notice_type": "rfp",
      "source_url": "https://www.svcleanenergy.org/wp-content/uploads/SVCE-E-Bike-Rebate-Program-Implementation-RFP.pdf#page=5",
      "request_source_url": "https://www.svcleanenergy.org/solicitations/",
      "request_quote": "seeks a qualified consultant to implement a Point-of-Sale E-Bike Rebate Program",
      "submission_method": "Email a PDF as specified in RFP §5.",
      "closes_at": "2026-12-21T17:00:00-08:00",
      "budget": {
        "amount": 500000,
        "currency": "USD",
        "scope": "total_program_including_rebates",
        "source_url": "https://www.svcleanenergy.org/wp-content/uploads/SVCE-E-Bike-Rebate-Program-Implementation-RFP.pdf#page=11"
      },
      "expected": "open_solicitation",
      "actual": "open_solicitation"
    }
  ],
  "guardrail_checks": [
    {
      "name": "No source",
      "actual": "unverified",
      "expected": "unverified"
    },
    {
      "name": "No request",
      "actual": "unverified",
      "expected": "unverified"
    },
    {
      "name": "No submission method",
      "actual": "unverified",
      "expected": "unverified"
    },
    {
      "name": "No deadline",
      "actual": "unverified",
      "expected": "unverified"
    },
    {
      "name": "At deadline",
      "actual": "closed",
      "expected": "closed"
    }
  ]
}
```
