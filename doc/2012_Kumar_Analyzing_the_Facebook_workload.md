# Analyzing the Facebook Workload

*(Invited Talk)*

Sanjeev Kumar *Facebook Inc. Menlo Park, CA, USA skumar@fb.com*

*Abstract*—Understanding the performance of Facebook is challenging for several reasons: massive scale; unique characteristics of the application; a rapidly evolving domain; and complex interactions between a larger number of infrastructure components. This talk will explain these challenges along with our approach to analyze and optimize the overall system.

#### I. FACEBOOK SCALE

Facebook is the largest social networking site. In June 2012, Facebook had 955 million monthly active users of which 552 million visited the site on average on a given day[1]. Facebook is also a platform that enables developers to build social apps, websites, and devices that integrate with Facebook. By March 2012, over 9 million apps and websites were integrated with Facebook[1].

At the same time, serving each user page request can require hundreds of machines to examine tens of thousands of pieces of data spanning dozens of services.

The large and active user base coupled with the complexity of serving each user page request pose a number of technical challenges that comes from operating at a massive scale.

# II. THE FACEBOOK "APPLICATION"

Facebook has a number of unique characteristics that make it challenging to serve web pages quickly and efficiently to users. The key aspect is that the social graph lies at the core of all activity on the site. The nodes in this graph represent not only users but also a variety of other entities like groups, businesses, bands, songs, events, and places. The edges in the social graph represent different types of relationships between the nodes. These include friendship, group membership, as well as actions like visiting a place, listening to a song, etc.

Serving pages on Facebook requires performing a variety of operations on the social graphs. Some operations (like new users or friendships) add nodes or edges to the graph. Other operations query the social graph to determine the relevant data to display on a given webpage. For instance, the news feed for a user is composed of the most relevant content in the neighbourhood of that user in the social graph.

A number of characteristics make social networking sites different from other web-based applications like web search and email. These characteristics pose significant challenges to serving web pages on Facebook efficiently. They include:

- Customized Pages: Most of the content on a Facebook page is completely customized for each user. This even includes operations like search on Facebook where the proximity to the user is a key input to the search ranking algorithm.
- Real-time updates: As new content (status updates, photos, friend requests, etc.) becomes available at a node of the social graph, it needs to be propagated along the relevant edges to neighboring nodes almost instantaneously.
- Complex social graphs: The structure of social graphs is fairly complex. New nodes and edges are introduced constantly. Users use Facebook to not only keep in touch with close friends and family but also reconnect with old friends. At the same time, new groups and celebrities can gain large following quickly.
- Active social graph: The social graph has a highdegree of connectivity [2]. To serve a user, the neighboring nodes in the social graph are constantly being accessed. This means that even when only a fraction of site's users are active at a given point in time, data at a majority of the nodes in the social graph is getting accessed and is active.

### III. CLUSTER ARCHITECTURE

Social networking is still evolving rapidly. In the last couple of years, Facebook has undergone major redesigns and rolled out a large number of new features on the site. At the same time, the Facebook platform API that is available to external developers is being used to develop novel social applications. These rapid changes require the infrastructure to be very flexible.

Figure 1 illustrates the organization of the different tiers at Facebook. Each tier uses commodity server machines for cost efficiency. Since each machine at every tier have multiple independent outstanding requests, the multiple cores on these machines can be utilized for processing these requests in parallel. A brief overview of the different tiers:

• Storage Tier: The storage tier has persistent copy of user data replicated across geographically distributed datacenters. It uses a variety of storage solutions: MySQL for the social graph, Haystack [3] for photos and videos, and HBase for messages [4]. In each instance, data is sharded across machines in the storage layer.

- Web Tier: The web tier receives the page requests from the users, gathers the necessary data from the other tiers, and generates the web page. The web server is stateless and does not cache any user-specific data. This simplifies the task of keeping data consistent as well as evenly distributing load between the web servers. The load balancer simply distributes the requests between the web boxes based on server load. Consequently, it is extremely unlikely that two consecutive web requests for a single user would be served by the same box.
- Caching Tier: Caching tiers (for instance, Memcache [5]) is used to cache data on the storage tiers. The caching tier serves two purposes. It reduces the load on the storage tier. It also reduces the sensitivity of the latency to the storage tier.
- Services Tier: Facebook employs dozens of custombuilt service tiers to optimize data fetching for the most common access patterns. Typically, these services hold a distributed index for searching and ranking a certain slice of user data. For instance, the newfeed service holds an index of all recent stories along with data (like number of views and comments on the story) to rank them for each user in real time.
- Data Warehouse: Facebook runs one of the largest data warehouses to analyze the large amounts of data collected. These are throughput-oriented systems and are capable of doing expensive offline analysis of the graph data.

Since the data is sharded across the different tiers using different sharding functions, a given web box could potentially interact with any of the machines in the other tiers. This results in an all-to-all communication pattern that makes it difficult to localize communication (say to within a rack or a row of machines).

# IV. CHALLENGES IN WORKLOAD ANALYSIS

This talk will focus on three different types of analysis in the order of increasing complexity as well as importance. First, synthetic component-level benchmarks are used to stress-test and measure the peformance of new versions of software as well as hardware. However, these rarely capture the full range of situations seen in production. Second, various levels of production tests (shadow testing, canary testing, and eventually full production rollouts) are ultimately needed to understand the true impact of a change. Finally, in an environment with complex interactions and where multiple changes (new products as well as new versions of infrastructure components) are in flight at any given point, it can be challenging to understand the actual impact of a particular change.

![](_page_1_Figure_8.jpeg)

Figure 1. A simplified view of Facebook infrastructure

## REFERENCES

- [1] *Facebook News Room*, https://newsroom.fb.com/.
- [2] J. Ugander, L. Backstrom, C. Marlow, and J. Kleinberg, "The anatomy of the facebook social graph," *Arxiv preprint arXiv:1111.4503*, 2011. [Online]. Available: http://arxiv.org/abs/1111.4503
- [3] D. Beaver, S. Kumar, H. C. Li, J. Sobel, and P. Vajgel, "Finding a needle in haystack: Facebook's photo storage," in *Proceedings of the 9th USENIX conference on Operating systems design and implementation*, 2010.
- [4] D. Borthakur, J. Gray, J. S. Sarma, K. Muthukkaruppan, N. Spiegelberg, H. Kuang, K. Ranganathan, D. Molkov, A. Menon, S. Rash, R. Schmidt, and A. Aiyer, "Apache hadoop goes realtime at facebook," in *Proceedings of the 2011 ACM SIGMOD International Conference on Management of data*, 2011.
- [5] *Memcached*, http://memcached.org/.

Sanjeev Kumar is an Engineering Manager at Facebook Inc. where he focuses on a variety of infrastructure projects including multi-datacenter architecture, BLOB storage (for photos and videos), fault tolerance, and power management. Prior to Facebook, Sanjeev was a Senior Staff Researcher at Intel Corp. where he investigated software, hardware, and applications for many-core architectures. Sanjeev holds a Ph.D. from Princeton University, a M.S. from Indiana University, and a B.Tech from Indian Institute of Technology, Chennai (all in Computer Science).