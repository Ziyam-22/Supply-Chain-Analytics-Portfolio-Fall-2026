# Risk, resilience and sustainability
Results from the Milestone 3 network model, the Milestone 4 supplier model and the final control tower. Data are synthetic.

## Biggest risks
| Risk | Why it matters | What to do |
|---|---|---|
| Karachi DC unavailable | 525,740 shippers a year go unserved. No backup nearby | Standby warehouse with a logistics partner; pre-build stock |
| Flavour supplier fails | Only one supplier. Plant availability falls to 86.8% | Approve a second supplier for 20% of volume |
| Ramadan demand in February 2027 | Forecast 153,058 shippers, 12% more than last February | Raise reorder points in January |

The full list of seven risks is in `risk_register.csv`. Likelihood and impact scores are my own judgement from 1 to 5.

## Sustainability
| | Today, 8 DCs | Cheaper network, 7 DCs |
|---|---|---|
| Tonne-km, million a year | 7.7 | 8.1 |
| CO2e, tonnes a year | 812 | 847 |

The cheaper network saves PKR 12.1 million a year but moves goods 4.3% further. The emission factor, 0.105 kg CO2e per tonne-km, is an assumption. Only road freight is covered.

## Files
- `risk_register.csv`: seven risks with evidence, action and owner
- `network_scenarios.csv`: six scenarios and four network models
