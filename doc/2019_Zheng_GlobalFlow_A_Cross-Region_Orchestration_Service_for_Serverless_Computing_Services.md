# GlobalFlow: A Cross-Region Orchestration Service for Serverless Computing Services

Ge Zheng and Yang Peng University of Washington Bothell, Bothell, WA 98011 {gezh, yangpeng}@uw.edu

*Abstract*—With the development of serverless computing, orchestration of multiple serverless computing services is highly desired by many cloud-based applications. In this paper, we present GlobalFlow, an orchestration service that can coordinate various geographically distributed but logically dependent serverless computing services through copy-based or connectorbased strategy. Through preliminary evaluation, the proposed service has demonstrated its effectiveness in orchestrating various AWS Lambda functions in different regions without significant overhead.

# I. INTRODUCTION

Serverless Computing, or Function as a Service (FaaS), has become a trending service model for the development of new cloud-based applications and systems [1]–[4]. Among existing serverless computing services, AWS Lambda [5] and Azure Functions [6] are the representative ones. Given the merits of serverless computing, more and more cloud-based applications are utilizing AWS Lambda or Azure Functions (hereafter, we call them microservices) in the development process. Echoing this demand, orchestration services such as AWS Step Functions [7] and Azure Logic Apps [8] are also offered to release developers from tedious work on managing and monitoring dependent microservices in complex applications. Instead of proactively synchronizing behaviors of an application's distributed microservices, developers only need to provide AWS Step Functions or Azure Logic Apps the operation workflow of microservices. Then, orchestration services can automatically trigger the execution of each microservice in the workflow and synchronize their behaviors and states given their dependencies. For example, Foodpanda applies AWS Step Functions to coordinate the application workflow of their food delivery service [7] and Theguardian employs AWS Step Functions to orchestrate data flow between multiple systems [7].

Although existing orchestration services can help promote the usage of serverless computing services, either AWS Step Functions or Azure Logic Apps has its own limitation. For example, Azure Logic Apps just supports Azure Functions written in C# and JavaScript, whereas Java and Python are leading programming languages in software development. AWS Step Functions, on the other hand, is unable to orchestrate AWS Lambda functions residing in different AWS regions. Moreover, neither of these two orchestration services can help developers make economical schedule and management of their workflows. For security, cost and performance reasons, however, it is highly necessary for a microservice to use resources in another region or collaborate with several microservices belonging to different regions. For example, when large surveillance data sets are in multiple AWS regions, in order to analyze the similarities between the data, an analytic program must access these geographically distributed data sets and apply the same analytic method. Considering the legal and cost concerns on copying data across regions, it is generally better or even a must to analyze the data in each region individually, and only compare the summarized anonymous result. Unfortunately, this process is not naturally supported by AWS Step Functions.

In this paper, we propose a "cross-region" orchestration service called GlobalFlow, which can coordinate multiple AWS Lambda functions required by an application logic but distributed in multiple regions. In GlobalFlow, two strategies are implemented to solve the "cross-region" problem in workflow execution. The first one is a copy-based strategy. With this method, all AWS Lambda functions are firstly copied to and executed in one region, which is determined by user or GlobalFlow itself. This strategy is suitable for applications whose workflow jobs do not require any data resources or the applications whose large-size data resources reside in one specific region. The second strategy is a connector-based strategy. In this strategy, the AWS Lambda functions in a workflow job are grouped based on the topology of the workflow and their residing regions, then a sub-workflow is generated for each group. At the same time, connectors (lightweight AWS Lambda functions) are generated for the communication between dependent groups. This strategy can deal with the case that AWS Lambda functions may need to access big data sets or other unique services only residing in its own region and it's illegally or costly to transfer plain data across regions.

In the rest of this paper, we present the design details of GlobalFlow and some preliminary evaluation results. We believe the availability of GlobalFlow and its promising future improvement can provide economical and efficient workflow orchestration service even across cloud service providers.

### II. DESIGN AND IMPLEMENTATION OF GLOBALFLOW

As shown in Figure 1, GlobalFlow contains three main components. The user interaction component provides web interfaces for managing user-contributed AWS Lambda functions, searching Lambda functions, and submitting and checking status of workflow jobs. The underlying storage component utilizes SQL database to store metadata about users and Lambda functions and NoSQL database to store source code of Lambda functions. The service logic component, which is the core of GlobalFlow, processes and executes regiondistributed Lambda functions of a workflow job.

Specifically, the service logic component is implemented with three modules: user management module, function management module, and workflow execution module. The user management module maintains basic information of GlobalFlow's users and supports users' sign-up, sign-in and signout activities. The function management module helps users

![](_page_1_Figure_0.jpeg)

Fig. 1. Components of GlobalFlow

perform management activities on their contributed AWS Lambda functions. The workflow execution module handles the real job on executing geo-distributed Lambda functions. These modules interact with both user interaction and data storage components to fulfill the core functions of GlobalFlow. In the rest of this section, we present the design details of the workflow execution module, which supports executing workflow jobs in expected regions across AWS regions. Two workflow execution strategies, a copy-based strategy and a connector-based strategy, are implemented in the module.

### A. Copy-based Strategy

In this strategy, all AWS Lambda functions needed by a workflow job are copied to and executed in one region, which is called *target region*. This target region can be either specified by a user or decided by GlobalFlow. After copying all Lambda functions to the target region, AWS Step Functions service is employed to execute the workflow in the target region. This strategy requires two critical tasks.

- 1) Target Region Selection: If a user specifies the target region, the workflow execution module simply follows user's selection; otherwise, it parses the workflow job's definition (a JSON file) to extract each required Lambda function's region. Based on the parsing result, it estimates the total cost (e.g., data transferring cost for Lambda source code, execution cost, etc.) to run the workflow job in each available AWS region. The region with the least cost is finally selected as the target region.
- 2) Lambda Function Recreation: After determining the target region, source code of Lambda functions is copied over to the target region. At the same time, information such as handlers, descriptions, and runtime settings are retrieved to facilitate creating corresponding Lambda functions in the target region. To avoid duplicated functions and support possible concurrent usage of the same function logic, a unique function ID will be generated as the new function name during the recreation process.

Finally, the workflow execution module triggers AWS Step Functions to execute the workflow with all Lambda functions in the target region, and return the execution results to users. The execution time and execution history are also provided to users, especially when the execution fails. After completing the workflow job, the copied code and newly created Lambda functions are deleted from the target region.

This copy-based strategy is particularly useful when some Lambda functions in a workflow need to use a large data set in a specific region. Compared to transferring data across regions, copying Lambda functions (typically in a much smaller size) to the region where data is available can save the overall operation time, cost and cloud computing resources.

#### B. Connector-based Strategy

Although the copy-based strategy can help save user's effort on manually executing Lambda functions in individual regions, it is inefficient when a workflow job contains Lambda functions that must utilize large data sets or other unique services only available in their own regions. In this case, copying Lambda functions or transferring data might be unfavored due to legal or cost reasons. To deal with this situation, a connector-based strategy is also developed, in which multiple "connector" Lambda functions are created to monitor and connect every Lambda function employed by a workflow job. This way, these geo-distributed Lambda functions and the needed data sets can stay in their residing regions without modification. This strategy requires four critical tasks.

- 1) Job Parsing: At first, the workflow's job definition is parsed based on the AWS State Machine Structure [7], in which "Task" and "Parallel" states are two primary states. Specifically, a "Task" state is a single unit of work, which is in fact a Lambda function. A "Parallel" state, on the other hand, contains several brunches, each of which is an array of objects that can be executed in parallel, and each object itself can be viewed as an individual workflow. By travelling through a workflow job's definition file, following information can be obtained.
  - The basic information of each state, including name, type, ARN, whether the state is an ending state, and whether the state has a next object.
  - All the "Task" states in the workflow.
  - All the "Parallel" states in the workflow and the ending object of each "Parallel" state.
  - Each state's predecessor and successor, which can be either a "Task" or a "Parallel" state.

With the retrieved information, the topology of the workflow job can be constructed, and state grouping and subworkflow creation tasks can be further conducted to enable the expected cross-region workflow execution.

- 2) State Grouping: To leverage AWS Step Functions' advantage on state synchronization and management, the connector-based strategy is designed to generate several subworkflows for each needed region such that they can be executed by AWS Step Functions in that desired region. To do so, Lambda functions are firstly grouped by their regions and dependency. In each group, all Lambda functions are logically coherent and physically in one region. Every group knows its starting state(s), ending state(s), and preceding group(s). For each region, there may exist multiple disconnected groups that are independent from each other.
- 3) Sub-workflow Creation: After all the states in a workflow job are divided into groups, one sub-workflow will be generated for each group. When creating these sub-workflows, connector Lambda functions shall also be created and added to each sub-workflow based on the group's preceding group.

- For a group who has no preceding group, no connector will be created, and this group is considered a starting sub-workflow. There may exist multiple starting subworkflows in practice.
- For a group who has only one preceding group, one connector will be created and added to this group's subworkflow as a new starting state. This connector monitors the execution status the preceding group's workflow.
- For a group who has multiple preceding groups, multiple connectors will be created and added as a "Parallel" state to this group's sub-workflow as a new starting state. These parallel Lambda functions then monitors the execution status of all preceding groups' workflows, which may run in one or multiple regions.

By adding a monitor state to each group's workflow, the original Lambda functions can stay without change.

*4) Workflow Execution:* After all sub-workflows are created, the next task is to trigger the execution of every subworkflow in a correct order. For this purpose, a directed graph is generated for all the sub-workflows. Based on the graph, a Lambda function is then utilized to invoke each subworkflow's execution in its residing region.

## III. PERFORMANCE EVALUATIONS

We have evaluated the performance of the proposed orchestration service with multiple workflow settings. Each of the test workflow jobs shown in Table I was executed with the copy-based method and the connector-based method. In each test, we specifically measured the processing and running time using either copy- or connector-based strategy, under various number of used Lambda functions and their dependency.

TABLE I TEST WORKFLOW JOBS

| job# | description                                                     |
|------|-----------------------------------------------------------------|
| 1    | sequential, 3 "Task" states, 1 function for copy, 1 connector   |
| 2    | sequential, 10 "Task" states, 1 function for copy, 1 connector  |
| 3    | sequential, 10 "Task" states, 5 functions for copy, 1 connector |
| 4    | sequential, 10 "Task" states, 5 function for copy, 5 connectors |
| 5    | parallel, 3 "Task" states, 1 function for copy, 2 connectors    |
| 6    | parallel, 10 "Task" states, 1 function for copy, 2 connectors   |
| 7    | parallel, 10 "Task" states, 5 functions for copy, 2 connectors  |
| 8    | parallel, 10 "Task" states, 5 functions for copy, 5 connectors  |

The processing and running time for all the test workflows are compared in Table II. Obviously, the processing time when using the connector-based method is shorter than the processing time when using the copy-based method. This is because the connector-based method only needs to parse a workflow job to get the topology and divide task states into groups for processing. Interaction with S3 storage, Lambda, or Step Functions operations is not involved during this period. Differently, the copy-based method needs to analyze the workflow, estimate cost, copy source code of Lambda functions residing outside the target region, and generate many new Lambda functions and a new workflow during the processing period.

The running time of a workflow when using the connectorbased method is longer than the running when using the copy-based method. During the actual running period, the copy-based method just uses AWS Step Functions to execute the new generated workflows. But for the connector-based method, several steps need to be completed, which includes creating connectors, generating sub-workflows for groups and executing the sub-workflows. Multiple operations on S3, Lambda, and Step Functions must be performed during the running period. The running time of a workflow increases with the growth of the number of newly created connectors.

TABLE II COMPARISON OF PROCESSING AND RUNNING TIME

| job# | processing (s) |           | running (s) |           | total (s) |           |
|------|----------------|-----------|-------------|-----------|-----------|-----------|
|      | copy           | connector | copy        | connector | copy      | connector |
| 1    | 1.58           | 0.04      | 0.77        | 7.02      | 2.34      | 7.06      |
| 5    | 2.16           | 0.09      | 0.71        | 8.81      | 2.87      | 8.90      |
| 2    | 1.91           | 0.08      | 1.72        | 8.49      | 3.63      | 8.57      |
| 6    | 1.95           | 0.05      | 1.92        | 9.63      | 3.87      | 9.68      |
| 3    | 8.58           | 0.05      | 3.22        | 8.75      | 11.80     | 8.80      |
| 7    | 10.17          | 0.04      | 2.00        | 12.84     | 12.17     | 12.88     |
| 4    | 8.27           | 0.07      | 2.32        | 13.97     | 10.59     | 14.04     |
| 8    | 7.24           | 0.04      | 2.04        | 14.62     | 9.28      | 14.66     |

### IV. CONCLUSION

In this paper, we present the design and implementation of GlobalFlow, a cross-region workflow orchestration service, which can effectively coordinate the execution of a group of geographically distributed AWS Lambda functions required by a cloud-based application. In GlobalFlow, the copy-based strategy, which can copy Lambda functions from multiple AWS regions into a target region and generate and execute a new workflow job in that target region. The connectorbased strategy keeps Lambda functions at their original residing regions but creates multiple connectors to monitor and synchronize dependent Lambda functions in a cross-region workflow job.

In the future, we plan to improve the copy-based strategy so that an algorithm can intelligently decide the best region to execute the workflow job with more complex data and function movement scenarios. Moreover, we will also investigate how to utilize the copy-based and connector-based strategy in a holistic manner to further bring down the overall execution time and cost. Ultimately, we will also extend GlobalFlow to handle Azure functions and provide a cross-region, crossprovider orchestration service for serverless computing.

# REFERENCES

- [1] A. L. Theo Lynn, Pierangelo Rosati, "A preliminary review of enterprise serverless cloud computing (function-as-a-service) platforms," *IEEE 9th International Conference on Cloud Computing Technology and Science*, 2017.
- [2] S. L. S. H. M. M. R. Eyal de Lara, Carolina S. Gomes, "Poster abstract: Hierarchical serverless computing for the mobile edge," *IEEE/ACM Symposium on Edge Computing*, 2016.
- [3] O. S. Stefan Nastic, Thomas Rausch, "A serverless real-time data analytics platform for edge computing," *IEEE Internet Computing*, vol. 21, pp. 64–71, 2017.
- [4] P. R. B. Garrett McGrath, "Serverless computing: Design, implementation, and performance," *IEEE 37th International Conference on Distributed Computing Systems Workshops,*, 2017.
- [5] Amazon, "AWS Lambda," https://aws.amazon.com/lambda/.
- [6] Microsoft Azure, "Functions build apps faster with a serverless architecture," https://azure.microsoft.com/en-us/services/functions/.
- [7] AWS, "AWS Step Functions," https://aws.amazon.com/step-functions/.
- [8] Microsoft Azure, "Logic Apps quickly build powerful integration solutions," https://azure.microsoft.com/en-us/services/logic-apps/.