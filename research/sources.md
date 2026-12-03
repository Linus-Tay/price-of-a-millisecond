# Sources

Every figure in this folder traces to a row here. All were accessed on 2026-11-29, except S41 (2026-12-03).

**How to read the "Checked" column**

- **Read**: the page or document text was read directly and the figure was seen in it.
- **Read (part)**: a long document was only partly readable. Figures used come from
  the part that was read.
- **Secondary**: the figure comes from a reputable summary of the original, not the
  original itself.
- **Third-party**: a price from a price-tracking site, not from AWS's own page.
  Re-verify before publishing.

| ID | Source | What it is used for | Checked |
|---|---|---|---|
| S1 | Aquilina, Budish and O'Neill, "Quantifying the High-Frequency Trading 'Arms Race'", NBER Working Paper 29011 (July 2021); published in the Quarterly Journal of Economics 137(1), pages 493 to 564. https://www.nber.org/papers/w29011 | Race frequency, share of volume, $5 billion global estimate, 17% liquidity cost, top-6 concentration | Read (abstract page) |
| S2 | UK Financial Conduct Authority, "Big bucks, small change" (insight article on FCA Occasional Paper 50). https://www.fca.org.uk/insight/big-bucks-small-change | 537 races a day, 5 to 10 microsecond margin, £2 prize, 0.42 basis points, £60 million UK total | Read |
| S3 | Bank for International Settlements, Working Paper 955 (August 2021), same paper. https://www.bis.org/publ/work955.htm | Cross-check of 0.42 basis points and 17% | Read (abstract page) |
| S4 | Budish, Cramton and Shim, "The High-Frequency Trading Arms Race: Frequent Batch Auctions as a Market Design Response", working paper dated 17 September 2013 (later Quarterly Journal of Economics, 2015). https://conference.nber.org/conf_papers/f69665.pdf | Spread Networks cost and timings, microwave timings, $75 million ES-SPY estimate, 97 ms to 7 ms, correlations | Read (part): first third verbatim. Working-paper figures, may differ from the published version |
| S5 | Federal Reserve Bank of Richmond, Econ Focus, "The Need for (Trading) Speed" (2015, third quarter). https://www.richmondfed.org/publications/research/econ_focus/2015/q3/research_spotlight | Plain-language confirmation of S4; $300,000 a month access fee ("per some reports"); the quoted sentence on the arms race | Read |
| S6 | Chicago Booth Review, "An Alternative to High-Frequency Trading" (December 2013). https://www.chicagobooth.edu/review/alternative-high-frequency-trading | 825-mile route, $300 million "reportedly", 16 ms to 13 ms | Read |
| S7 | Laughlin, Aguirre and Grundfest, "Information Transmission Between Financial Markets in Chicago and New York" (2013; later in The Financial Review 49(2), 2014). https://arxiv.org/abs/1302.5966 | 1,179 km and 3.93 ms limit, fibre and microwave one-way latencies, 15 networks, $8 million per link, $500 million total | Read (part): abstract and first third of the body |
| S8 | Wikipedia, "EXA Express" (formerly Hibernia Express). https://en.wikipedia.org/wiki/EXA_Express | 4,600 km, 58.95 ms, in service September 2015 | Secondary. The original press release could not be read. The page does not say whether 58.95 ms is one way or round trip; the physics in note 2 implies round trip |
| S9 | Shkilko and Sokolov, "Every Cloud Has a Silver Lining: Fast Trading, Microwave Connectivity, and Trading Costs", Journal of Finance 75(6), 2020, pages 2899 to 2927. https://econpapers.repec.org/RePEc:bla:jfinan:v:75:y:2020:i:6:p:2899-2927 | Finding that rain disruptions lower adverse selection and trading costs | Read (abstract) |
| S10 | Shkilko and Sokolov, Bank of Canada workshop slides (2017). https://www.bankofcanada.ca/wp-content/uploads/2017/07/every-cloud-silver-lining.pdf | The 7%, 5% and 17.8% figures | Read. Slides from an earlier version, not the published paper |
| S11 | Baron, Brogaard, Hagströmer and Kirilenko, "Risk and Return in High-Frequency Trading", Journal of Financial and Quantitative Analysis 54(3), 2019, pages 993 to 1024. https://ideas.repec.org/a/cup/jfinqa/v54y2019i03p993-1024_00.html | Relative latency explains performance differences | Read (abstract) |
| S12 | Tivnan and co-authors, "Fragmentation and inefficiencies in US equity markets: Evidence from the Dow 30" (arXiv 1902.04690). https://arxiv.org/pdf/1902.04690 | 120 million price dislocations, $160 million opportunity cost, Dow 30, 2016 | Read (part) |
| S13 | Corning, "SMF-28e+ Optical Fiber Product Information", sheet PI1463, issued July 2025. https://www.corning.com/media/worldwide/coc/documents/Fiber/product-information-sheets/PI-1463-AEN.pdf | Group index of fibre: 1.4674 at 1310 nm, 1.4679 at 1550 nm (typical values) | Read |
| S14 | The Register, "Microwaves thrash fibre on speed... if you like two-nines uptime" (27 February 2013). https://www.theregister.com/2013/02/27/microwave_versus_fibre/ | Refractive index of air and glass; 1% downtime quote; 99.999% claim | Read. Journalism; its distance figure for the route is not used because it conflicts with S7 |
| S15 | Quincy Data press release, "Quincy Data Lowers Latency with McKay Brothers Upgrades" (12 May 2016). https://quincy-data.com/media/20160512-quincy-data-lowers-latency-with-mckay-brothers-upgrades | 3.982 ms Aurora to Carteret, 3.986 ms to Mahwah, 4.015 ms to Secaucus, one way | Read. Operator's own claim |
| S16 | WatersTechnology, "Quincy: Latency Reductions 'Nearing Perfection' on Aurora-NJ Data Network" (13 May 2016). https://waterstechnology.com/technology/2458066/quincy-latency-reductions-nearing-perfection-on-aurora-nj-data-network | 4.012 ms in July 2015; rack-to-rack measurement | Read (part): free opening paragraphs |
| S17 | McKay Brothers press release (23 April 2013). https://www.prnewswire.com/news-releases/mckay-brothers-opens-another-route-with-best-known-latency--aurora-cermak-service-clocks-in-at-370-microseconds-204330931.html | 370 microseconds round trip Aurora to Cermak | Secondary: taken from a summary of the page, not the full text |
| S18 | AWS, "Regions and Availability Zones" (page updated 17 November 2026) and the whitepaper "AWS Fault Isolation Boundaries: Availability Zones". https://aws.amazon.com/about-aws/global-infrastructure/regions_az/ and https://docs.aws.amazon.com/whitepapers/latest/aws-fault-isolation-boundaries/availability-zones.html | Availability Zones within 100 km; single-digit millisecond latency | Read |
| S19 | Harvard Law School Forum on Corporate Governance, "The Investors' Exchange" (4 October 2016). https://corpgov.law.harvard.edu/2016/10/04/the-investors-exchange | IEX 350 microsecond delay; SEC approval on 17 June 2016 | Read |
| S20 | DoiT, EC2 price pages for c7i.large, c7i.xlarge and c7i.2xlarge in us-east-1. https://www.doit.com/compute/spot/us-east-1/c7i.large | c7i On-Demand and Spot prices | Third-party. The page address contains "spot" but the page lists both; the On-Demand figure is the one used. Undated; the site says data may be out of date. The 24xlarge and metal rows come from its family table only |
| S21 | Holori, c6in.24xlarge price page (last updated 17 April 2026). https://calculator.holori.com/aws/ec2/c6in.24xlarge | c6in.24xlarge On-Demand, Savings Plan and Reserved prices | Third-party. Seven months old at time of access |
| S22 | AWS, "Amazon EC2 On-Demand Pricing". https://aws.amazon.com/ec2/pricing/on-demand/ | Per-second billing with 60-second minimum | Read. Price tables did not load, so no prices were taken from this page |
| S23 | AWS EC2 User Guide, "Placement groups" and "Placement strategies". https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/placement-groups.html | Cluster placement group definition; no charge; single zone; no Dedicated Hosts | Read |
| S24 | AWS, "Amazon EC2 Dedicated Instances pricing". https://aws.amazon.com/ec2/pricing/dedicated-instances/ | $2 per hour per Region fee | Read |
| S25 | AWS, "Dedicated Hosts pricing" and the billing page of the EC2 User Guide. https://aws.amazon.com/ec2/dedicated-hosts/pricing/ and https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/dedicated-hosts-billing.html | Per-host, per-second billing | Read. No hourly dollar price could be read |
| S26 | AWS Local Zones overview and FAQ. https://aws.amazon.com/about-aws/global-infrastructure/localzones/faqs/ | Local Zones purpose and payment options | Read |
| S27 | AWS for Industries blog, "Modernizing trading workloads with next-generation AWS Outposts racks" (1 May 2025). https://aws.amazon.com/blogs/industries/modernizing-trading-workloads-with-next-generation-aws-outposts-racks/ | Nasdaq "low double-digit microsecond" quote; PTP | Read. Vendor marketing; treat as a claim |
| S28 | AWS for Industries blog, "Rethinking the low latency trade value proposition using AWS Local Zones" (3 June 2022). https://aws.amazon.com/blogs/industries/rethinking-the-low-latency-trade-value-proposition-using-aws-local-zones/ | About 50 µs same zone, about 400 µs across zones (Proof Trading), 1 ms Local Zone to exchange | Read. Vendor blog quoting a customer; from 2022 |
| S29 | AWS for Industries blog, "Aeron on AWS: 2025 Performance Benchmark Results" (12 February 2026). https://aws.amazon.com/blogs/industries/aeron-on-aws-2025-performance-benchmark-results/ | Measured p50, p99, p99.9 messaging latency on EC2 | Read. Vendor benchmark; application-level round trip, not raw network |
| S30 | AWS Network Manager documentation, "How Infrastructure Performance works". https://docs.aws.amazon.com/network-manager/latest/infrastructure-performance/how-nmip-works.html | What latency metrics AWS publishes | Read |
| S31 | Nasdaq Rulebook, "General 8: Connectivity" (latest change operative 13 September 2026). https://listingcenter.nasdaq.com/rulebook/nasdaq/rules/Nasdaq%20General%208 | Co-location cabinet, power and fibre fees | Read |
| S32 | Nasdaq, "U.S. Equities Price List 2025, 2026, 2027". https://www.nasdaqtrader.com/content/ProductsServices/PriceList/Nasdaq_US_Equities_Price_List_2025_2026_2027.pdf | Depth-of-book data fees | Read |
| S33 | US Securities and Exchange Commission, press release 2013-222, "SEC Charges Knight Capital With Violations of Market Access Rule" (16 October 2013). https://www.sec.gov/news/press-release/2013-222 | Knight Capital incident facts and findings | Read |
| S34 | European Commission, MiFID II Regulatory Technical Standard 6 (text of 19 July 2016, later adopted as Delegated Regulation (EU) 2017/589). https://ec.europa.eu/finance/securities/docs/isd/mifid/rts/160719-rts-6_en.pdf | Kill functionality, pre-trade controls, monitoring, testing | Read (part): Articles 7 to 16 verbatim. This is the Commission's 2016 text; confirm article numbers against the published regulation before quoting |
| S35 | Virtu Financial, Form 10-K for fiscal year 2024 (filed 21 February 2025). https://www.sec.gov/Archives/edgar/data/1592386/000159238625000055/virt-20241231.htm | Quote that risk management "adds a layer of latency" | Read (part): business and risk sections only. No financial figures are used |
| S36 | A-Team Insight, "MiFID II: Putting the Clock Back". https://a-teaminsight.com/mifid-ii-putting-the-clock-back | 100 microsecond clock accuracy, 1 microsecond granularity for high-frequency trading | Secondary, and it describes the 2015 draft of the rule. Confirm against final RTS 25 |
| S37 | IEEE Spectrum, David Schneider, "Financial Trading at the Speed of Light" (23 September 2011). https://spectrum.ieee.org/financial-trading-at-the-speed-of-light | Background reading only. Gives 13.3 ms round trip for the Spread cable | Read |
| S38 | DoiT, c7i.large price pages for ap-southeast-1, us-west-2 and us-east-2. https://www.doit.com/compute/spot/ap-southeast-1/c7i.large | c7i.large prices outside us-east-1 | Third-party. Undated |
| S39 | Economize, AWS inter-region latency pages. https://www.economize.cloud/resources/aws/latency/ap-southeast-1-vs-us-east-1/ and https://www.economize.cloud/resources/aws/latency/us-east-1-vs-us-east-2/ | 220.54 ms Singapore to N. Virginia; 13.65 ms N. Virginia to Ohio | Third-party. No method, date or one-way/round-trip label given; treated as round trip |
| S40 | Holori and Economize, c6in.large price pages (updated 13 September 2026 and 26 November 2026). https://calculator.holori.com/aws/ec2/c6in.large | c6in.large at $0.1134 per hour, used to derive the c6in.16xlarge price | Third-party. Two sites agree |
| S41 | AWS Price List API, EC2 offer files for us-east-1, us-east-2 and ap-southeast-1 (publication date 2026-12-01, prices effective 2026-11-01). https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonEC2/current/us-east-1/index.csv (swap the Region code for the others) | On-Demand Linux prices for every instance used: c7i.large, c7i.xlarge, c7i.2xlarge, c7i.24xlarge, c7i.metal-24xl, c6in.large, c6in.16xlarge, c6in.24xlarge | Read. AWS's own machine-readable price list. Filtered to On-Demand, Linux, shared tenancy, no pre-installed software. Confirms S20, S21, S38 and S40 |

## Things looked for and not found

Stated so nobody assumes they were checked.

- The average *duration* of a race in [S1]. Only the winner's margin (5 to 10 microseconds) was confirmed.
- A build cost for the Hibernia Express cable.
- An hourly price for a C7i Dedicated Host.
- A raw network latency figure published by AWS itself for two instances in a cluster placement group. Only customer and partner figures exist in the sources read.
- A trading firm's annual spend on communications and data. The filing was only partly readable, so no figure is used.
- The size, in microseconds, of the improvement Nasdaq's "10 Gb Ultra" connection gives over standard 10 Gb.

## Before publishing the article

1. ~~Re-check every AWS price against the AWS console or Pricing Calculator.~~ Done on 2026-12-03 against the AWS Price List API [S41]; all matched. Repeat if publishing much later.
2. Check the figures marked "Read (part)", "Secondary" or "draft" against the final published versions, especially S4, S10, S34 and S36.
3. Keep the year next to every figure. Most of the academic evidence is from 2005 to 2016.
