# DNS feature dictionary

The current feature vector is generated per client IP and fixed UTC time window. It is a behavioural representation for unsupervised anomaly ranking; it does not itself declare malicious intent.

| Feature group | Features | Use |
|---|---|---|
| Volume | query_count, queries_per_second | Detect unusual client activity volume |
| Diversity | unique_domains, unique_query_types, unique_domain_ratio | Detect broad or rapidly changing lookup behaviour |
| DNS errors | servfail_count, nxdomain_count, refused_count, failure_ratio | Identify unusual resolution failure patterns |
| Query-name shape | mean_domain_length, max_domain_length, mean_subdomain_depth, max_subdomain_depth | Identify unusually long or deeply nested names |
| Label structure | mean_label_length, max_label_length, numeric_label_ratio, long_label_ratio | Identify long or numeric labels often seen in tunnelling-like traffic |
| Entropy | mean_qname_entropy, max_qname_entropy | Measure character diversity in queried names |
| Record types and repetition | txt_query_ratio, aaaa_query_ratio, repeated_query_ratio | Capture shifts in DNS record-type mix and repetitive activity |

Thresholds and anomaly labels are model outputs, not hard-coded security verdicts. Tune the time window and feature set against representative enterprise telemetry. Validate precision, recall and false-positive rates against a labelled holdout set before enabling automatic SOC escalation.
