---
id: faqs
sidebar_position: 29
---

# Glows.ai GPU Rental Platform FAQ

This page covers frequently asked questions about the Glows.ai GPU rental platform, including data storage, instance environments, connection methods, automated deployment, billing, and service guarantees. If you need further assistance, please [Contact Us](#contact-us) through the official support channels.

## Instance Types and Permissions

### Are Docker and K8s supported? What is the difference between a VM (virtual machine) and a Container?

Glows.ai provides two underlying cloud service types: VM and Container.

- Container instances provide more preconfigured base environments, making environment setup simpler. However, they do not support using Docker within the instance or modifying underlying software such as NVIDIA drivers.
- VM instances provide higher privileges and support custom GPU drivers, Docker, systemctl, and other capabilities. They are suitable for workloads that require full system control.

When creating an instance, selecting a `Windows` or `For VM` type Image creates a VM instance.

### Why am I not logged in as root after accessing a VM instance, and why do commands such as docker have insufficient permissions?

VM instances log in as the glows user by default. When root privileges are required, run:

```bash
sudo su
```

This switches to root. The password is the SSH password for the glows user in Access on the instance page.

If you only want to run a single command, you can also add sudo directly before it, for example `sudo docker ps`.

### Do I have root privileges?

Yes. Instances log in with the root account by default. You can also create other users after logging in.

### Can I choose my own OS environment?

The platform currently provides Ubuntu family OS environments and Windows Server 2022. For general use cases, we recommend choosing Ubuntu first. If you require another OS, you can [Contact Us](#contact-us) to submit your requirements for evaluation.

### Can the Windows environment experience lag or instability during remote operation?

When operated through remote desktop, Windows may lag due to network conditions, the graphical interface, and workload. If your task does not depend on Windows, we recommend using a Linux environment for a more stable training and inference experience.

### Can customers update the NVIDIA Driver themselves?

This depends on the instance type:

- Container instances do not currently support replacing the NVIDIA Driver yourself.
- For VM instances, customers can download and update the Driver themselves. If needed, the platform can provide technical support and the official NVIDIA download link.

### Can I view GPU/CPU utilization, memory, disk, and other information in real time?

Yes. After an instance is created, the Monitor feature on the instance page lets you view trends for metrics such as CPU/GPU utilization, GPU memory, system memory, and disk space.

## Connections and Ports

### Which remote connection methods are supported?

Ubuntu instances support SSH and JupyterLab, while Windows instances support RDP. We recommend using the connection methods provided by the platform. If you need other connection tools, you can install the relevant services after logging in to the instance.

### Does `tw-02.access.glows.ai` in the RDP connection URL indicate the region where the instance is located?

Not necessarily. The `tw-02` in the connection URL may be an access node code and does not represent the region where the actual compute host is located. Please refer to the deployment region shown on the instance page.

### Why does SSH automatically disconnect after being idle for a while, showing "closed by remote host" or "Broken pipe", and how can I prevent this?

This is usually caused by network fluctuations or a long period of inactivity. The instance itself continues to run normally.

Add keepalive settings when connecting so that your computer periodically sends signals to the server. This prevents the connection from being disconnected due to inactivity:

```bash
ssh -o ServerAliveInterval=30 -o ServerAliveCountMax=6 -p <port> glows@<host>
```

A signal is sent every 30 seconds. The connection is considered disconnected only after 6 consecutive missed responses (about 3 minutes).

### A service is running in my instance. How can I access it externally? (For example, port 8000)

1. Set the service host to `0.0.0.0`. If it is set to `localhost` or `127.0.0.1`, only the machine itself can connect to it.
2. On the instance page, click New Port Forwarding, enter the service port (for example, 8000), and select HTTPS to generate a public URL.

Note: The port in the URL will not be 8000. It will look like `:23456` (as shown in the image: after clicking Copy, the URL will not use 8000). The platform maps the port on the machine to another unused port to prevent conflicts when everyone uses 8000.

### How can I make a port publicly available when my instance starts?

When creating an instance with the SDK, include the port to open in `ports`, for example:

```json
"ports": "[{\"port\":8000,\"protocol\":2}]"
```

After the instance is Running, this port will also appear in the platform's Access tab. The corresponding URL is also included in `accesses` returned by the instance query API (for example: `https://tw-07.access.glows.ai:23456?token=xxxxxxx`).

Note: The service inside the machine still uses port 8000, but the port in the public URL is assigned by the platform, for example, `:23456`.

### How can I assign a fixed URL to my service?

You can use Bind IP and start the machine with the SDK API. Include `public_ip_id` when creating the instance, then specify the public port with `exposePort` in `ports`.

For example:

```json
"public_ip_id": "net-xxxxxxxx",
"region_name": "TW-03",
"ports": "[{\"port\":8000,\"protocol\":2,\"exposePort\":18080}]"
```

The address will be "Bind IP:exposePort", for example `11.11.11.11:18080`. If you release the instance and recreate it with the same settings, the address will remain unchanged.

Note:

- If you release the Public IP and create it again, the URL will be reassigned. Keep the Public IP active while using it.
- The same `exposePort` on the same IP can only be used by one instance.

### Will the IP/DNS change after an instance is shut down or restarted?

It may change. If you need a more stable service endpoint, we recommend using Auto Deploy to fix the service link and designing your own traffic distribution strategy.

## DataDrive

### Where can I view files uploaded to DataDrive?

Select to mount DataDrive when creating an instance. After logging in to the instance, you can view the files in the `/datadrive` directory.

```bash
ls /datadrive
```

### How do I specify mounting DataDrive when creating an instance with the SDK?

No additional specification is needed. Instances created with the SDK mount DataDrive by default, and you can use it at `/datadrive` after startup.

### Why do I need to reset permissions to read DataDrive after mounting it?

Usually, you do not need to set permissions because the default glows user already has read and write access to DataDrive and can read it directly.

Additional configuration is usually needed only when you create other users or when tools run under another user, for example, when linking a DataDrive folder to a VM for internal tools to read.

In this case, you can configure the users, permissions, and links, then take a Snapshot. When you start an instance from this Snapshot later, you will not need to configure them again each time.

### Can multiple instances share the same DataDrive?

Yes. Instances in the same region can share data by mounting DataDrive. Before running production tasks, we recommend creating a test instance to confirm that the Image environment, paths, and permissions match your workflow.

### Can I add or mount DataDrive to an already running VM?

Currently, adding a DataDrive mount to an already running instance is not supported. Please select the DataDrive you need to mount when creating the instance.

### Will my data be lost if the `/datadrive` directory disappears after restarting an instance with DataDrive mounted?

No. DataDrive data will not be lost when an instance is restarted. If it is not mounted automatically after restarting, run the following command inside the instance to mount it manually:

```bash
sudo mount -t virtiofs DataDrive /datadrive
```

This usually occurs because automatic mounting was not triggered during the restart process. The platform will continue to optimize the relevant process.

### Can I upload or download data without starting an instance?

Yes. DataDrive supports offline uploads and downloads, so you do not need to start a GPU instance first.

- DataDrive tutorial video: [https://www.youtube.com/watch?v=_MtYfNKQ3xA](https://www.youtube.com/watch?v=_MtYfNKQ3xA)
- DataDrive PC version: [https://glows.ai/datadrive](https://glows.ai/datadrive)

### Can I upload an entire folder at once in the DataDrive web version?

Currently, the DataDrive web version primarily supports uploading individual files. To upload an entire folder, we recommend compressing it into a single file before uploading, or using the DataDrive PC version.

DataDrive PC version download link: [https://glows.ai/datadrive](https://glows.ai/datadrive)

### What should I do if uploading a large file fails in the DataDrive web version?

We recommend using the DataDrive PC version instead. The PC version supports Windows and macOS and is suitable for uploading or downloading large files and folders.

Download link: [https://glows.ai/datadrive](https://glows.ai/datadrive)

### Can I transfer data to DataDrive using commands?

Yes. If you need to use the API or commands, refer to the [Glows DataDrive Operation Guide](https://hackmd.io/@HulblT-3TB2jIrg2ZPZpyA/glows-dd-api). This method is more suitable for customers with development experience; for general use cases, we recommend using the DataDrive web version or PC version first.

### How do I transfer local models and Python code to a Glows.ai instance?

We recommend using DataDrive first:

1. Upload local files to DataDrive.
2. Mount DataDrive when creating the instance.
3. After logging in to the instance, access the files in the `/datadrive` directory.

If the instance is already running, you can also use `scp` to transfer files. The following is an example of transferring files from a local Windows computer to `/home` on the instance:

```bash
scp -P 23675 -r C:\Users\Data root@tw-03.access.glows.ai:/home
```

The SSH connection address and port may differ for each instance. Please refer to the information displayed on the instance page.

### Can DataDrive in different regions be synchronized directly?

Cross-region direct synchronization of DataDrive is not currently supported. To migrate data from TW-01 to TW-02, first download it to your local computer, then upload it to DataDrive in the target region.

### What causes the `Disk quota exceeded` error when writing to DataDrive?

This error usually indicates insufficient storage space. Common causes include:

- The DataDrive capacity has been fully used. Delete unnecessary files or expand the capacity on the Storage page.
- The Storage plan has expired. Renew it before you can continue using it.

### All files on my DataDrive have been deleted. Why is there still usage (e.g., 186 bytes), and why can't I reduce the Storage quota?

Usually, hidden files are still taking up space. For example, when files are deleted in Linux, they may first be moved to a hidden Trash folder (such as `/datadrive/.Trash-0`), which is not visible with a normal `ls` command.

1. Start an instance with this DataDrive mounted (the cheapest CPU machine is sufficient), and run `ls -alh /datadrive` to view hidden files
2. After confirming that the files are no longer needed, delete them, for example, `rm -rf /datadrive/.Trash-0`
3. Return to Storage Space and adjust the quota again

### Why does the Storage page still show used capacity after my DataDrive has been cleared?

After deleting data through the DataDrive interface, the Storage page usually takes 5-10 minutes to synchronize its status. To check actual usage, create an instance in the same region and mount the DataDrive, then run:

```bash
# 查看總儲存使用量
df -h

# 查看 /datadrive 下各檔案與資料夾
ls -alh /datadrive
```

The Ubuntu file system may temporarily store some deleted files in `/datadrive/.Trash-0`. If you confirm they are no longer needed, run the following command to permanently delete them:

```bash
# 此操作無法復原，請確認路徑後再執行
rm -rf /datadrive/.Trash-0
```

## Snapshot

### Does the Glows.ai Snapshot feature retain installed software and data?

Yes. A Snapshot saves the files, settings, installed software, and configuration content in the instance at the time the Snapshot is created, but it does not include data in the DataDrive.

### How can I use Snapshots more efficiently?

Snapshots save changes on the instance disk. We recommend keeping environments, packages, and system settings on the instance disk, while storing datasets, model weights, and code on the DataDrive. This reduces Snapshot size and speeds up the creation of new instances from Snapshots.

When using a Snapshot across regions, the speed of creating a new instance is affected by the Snapshot size and network transfer conditions. Therefore, we recommend keeping Snapshots compact.

### Can Snapshots be exported?

No. Snapshots use an internal snapshot format for the Glows.ai platform and cannot currently be exported directly.

### After starting from a Snapshot, will my previous Port Forwarding settings remain? Will the URL change?

No, and the URL will also change.

Port Forwarding is an externally accessible channel allocated by the platform (a channel for connecting to this machine from outside). Its settings are on the platform, not on the machine. Therefore, you need to create a new `New Port Forwarding` every time you start from a Snapshot. The services inside the machine itself (whether they are running and which port they listen on) are stored on the disk and are saved by the Snapshot.

### My previously saved Snapshot had VNC, but VNC is gone after starting it again. Why can't I see the VNC port link after creating an instance from a Snapshot?

First, check whether the VNC service is running, then check whether the corresponding port has been opened on the platform.

1. After logging in through SSH, check whether the VNC service has started normally. Run `ss -napt | grep 5901` or `ps aux | grep vnc` to check port listening and process status
2. If the VNC service is running normally, click New Port Forwarding on the platform and set the port corresponding to the VNC service (the port that the VNC service listens on within the machine; for example, VNC commonly uses 5901.)
3. If VNC is not running, start the VNC service first. If the Image does not include VNC preinstalled (for example, an Ubuntu Image), you need to install it yourself first.

### After booting from a Snapshot, my service does not start automatically. How do I configure it to start automatically on boot?

Settings depend on the instance type:

- **Container**: Add the service start command to `/usr/bin/glows_init.sh`
- **VM**: Configure automatic startup on boot with systemd. For instructions (using automatic startup of a Docker container as an example), see: [How to Automatically Restart a Docker Container on Boot on Glows.ai](https://glows.ai/article/ubuntu_docker_restart_boot)

## Storage Plans

### Are DataDrive and Snapshot automatically deleted after a Storage plan expires?

They are not deleted immediately. DataDrive and Snapshot are managed through Storage plans; after a plan expires, data is retained in a recoverable state for a period of time, but you must renew the plan before they can continue to be used normally. To avoid affecting your tasks, we recommend renewing before the plan expires.

### How do I downgrade my Storage plan when renewing it?

If you want to downgrade from a higher-capacity plan to a lower-capacity plan, first ensure that your current actual usage is below the capacity of the target plan.

For example, if your current plan is 300GB and you want to renew with a 200GB plan, you must first reduce your actual usage to below 200GB. You can delete files you no longer need from DataDrive, Snapshot, or Images.

After cleanup, confirm that your usage is below the capacity of the target plan.

Click `Modify`, adjust the total allocated quota to be less than or equal to the capacity of the target plan, then click `Update`.

After completing this, click `Upgrade` to select a lower-capacity plan.

### If I update the Storage Space plan size, do running instances need to remount DataDrive for the new size to take effect?

No remounting is required. Data is synchronized in real time, and you can expand capacity at any time.

### How is storage billed?

Storage is billed by plan or usage. For specific pricing, refer to the information displayed on the platform's Storage page. For bulk purchases or enterprise requirements, please [Contact Us](#contact-us) to discuss your needs.

## Custom Images

### How do I upload a custom Docker Image?

See the official guide: [Upload a Custom Docker Image](/docs/upload-custom-docker-image)

### What should I do if an Image file is too large and an unstable network connection or page navigation interrupts the upload?

The platform supports resumable uploads. Even if the upload is interrupted, you can continue uploading from where it stopped without restarting.

### What does the `.partial` file extension mean?

`.partial` is a temporary file generated by the system while a file is being uploaded. It disappears automatically after the upload is complete and does not affect normal use.

## Auto Deploy and API Automation

### Is automatic scaling supported?

Yes. The platform provides the Auto Deploy feature, which can automatically create instances and start services when requests are received, then release instances after they become idle.

A typical workflow is as follows:

1. A client sends a request to the Auto Deploy link.
2. The Glows.ai backend creates an instance according to the configuration.
3. It runs the Service Start Command you configured.
4. It forwards the request to the service port you configured.
5. It returns the processing result.
6. If no new requests are received for longer than the configured idle time (Instance Idle Retention Period), the platform automatically releases the instance.

If you have concurrency requirements, we recommend using your own traffic distribution strategy together with multiple Auto Deploy configurations.

### Is CLI or API-based automated deployment available?

- **API**: Yes. Glows.ai provides an SDK HTTP API that you can use to create, query, and release instances, as well as configure ports, networking, and Snapshots. You can create an SDK Token yourself: open `https://platform.glows.ai/profile` → `Platform Setting` → `SDK Token` → `New Token`. API documentation: [https://sdkdoc.glows.ai](https://sdkdoc.glows.ai)
- **Auto Deploy**: It is currently configured through the web interface, and the SDK API does not provide Auto Deploy functionality. If you need to programmatically control startup and shutdown, you can use the SDK API to operate instances directly.

### Can I start and stop machines through the API to avoid idle charges?

Yes. Create an instance using the SDK API (`POST /instance`) and release it when it is no longer needed (`DELETE /instance`).

## Network and Enterprise Plans

### Does the platform sell network traffic? Are fixed bandwidth or fixed IP addresses available?

Under normal circumstances, the platform does not charge additional data transfer fees. Fixed IP addresses (Bind IP) can be purchased directly on the platform. If you need advanced network capabilities, such as fixed 1Gbps bandwidth, you can apply to purchase them as an add-on. The sales and technical teams will confirm your requirements before enabling the service.

### Can I use a private enterprise network range or restrict access through a VPN?

Yes. The platform provides an IP ACL feature that lets you configure IP addresses allowed to access instances, for example, allowing connections only from your company's VPN network range.

### Can existing servers or GPU machines be integrated into Glows.ai?

Project feasibility can be assessed through hybrid cloud or private cloud plans to integrate on-premises CPU/GPU machines as part of a compute resource pool. Specific feasibility must be confirmed by the technical team based on hardware, network, and deployment requirements.

If you have such needs, please [Contact Us](#contact-us).

### Does the private cloud support adding CPU machines and managing them centrally?

Yes. Private cloud plans can integrate local non-GPU machines as needed and provide centralized management and scheduling capabilities. Specific plans require project assessment.

## GPU Resources

### Do H100/H200 GPUs support NVIDIA MIG partitioning?

H100/H200 GPUs deployed on the Glows.ai platform support NVIDIA MIG capabilities. The specific availability and configuration depend on the product plan and actual resource availability.

### Are GPUs available only for full-GPU rental?

Currently, the platform primarily offers full-GPU rental.

### Is NCCL communication supported between GPUs?

Yes. NCCL can be used for distributed training and multi-GPU data synchronization.

### Is there a launch plan for the vGPU feature?

A formal launch date for vGPU has not yet been announced. If you have needs related to partial GPU memory, cost control, or GPU virtualization, you can compile your use cases and provide them to us for evaluation.

### Question: `測試：這是新的一題？`

Answer: `這是測試答案。`

## Applications (ComfyUI, FramePack)

### What should I do if I cannot download videos after generating them with tools such as FramePack?

First, confirm that the instance has not been released, then try downloading the file manually through JupyterLab:

1. Open JupyterLab for the instance.
2. Go to `/FramePack/outputs/`.
3. Find the generated `.mp4` file.
4. Right-click the file and select `Download`.

If you still cannot download it, please take a screenshot and [contact platform technical support](#contact-us).

### How should I handle missing custom nodes after importing a workflow into ComfyUI?

First, create an instance and load the workflow, then provide a screenshot of the error or the message indicating the missing nodes. Platform technical support can help confirm which custom nodes or dependencies need to be installed.

### What does it mean when ComfyUI indicates that a Model is missing while testing WAN 2.1?

This usually means that the model has not been loaded correctly. Please confirm that the model file location, workflow settings, and model name are correct. If the issue persists, please provide a screenshot of the error for technical support to analyze.

## Account, Billing, and Top-Up

### Can I register with a regular Email address instead of Gmail?

The system currently supports registration with Gmail and GitHub by default. If you need to create an account using a regular Email address, please contact the technical or sales team for evaluation and assistance.

### Is there a minimum amount for online top-up?

Yes. The minimum online top-up amount on the platform is USD 10, with increments of USD 10.

### What should I do if I forget to top up and run out of credits?

After your credits are depleted, the system automatically creates a Snapshot for running instances and shuts them down. After topping up again, you can restore the environment from the automatically created Snapshot.

### Is there a minimum rental period?

No. The platform uses a pay-as-you-go billing model, so you only pay for what you use. When an instance is not running, no GPU compute charges are incurred; only storage fees are charged based on actual usage.

### Can I stop compute charges after releasing an instance and retain only storage charges?

Yes. When you temporarily do not need to run training or inference tasks, you can release the instance (Instance) to stop billing for GPU compute resources, while retaining the necessary data or environment through DataDrive and Snapshot.

- For data files such as models, datasets, and code, we recommend storing them in DataDrive. DataDrive supports uploading and downloading data without starting an instance.
- For content you need to reuse later, such as Python packages, system software, and environment settings, click `Take Snapshot` before releasing the instance to create an environment Snapshot.
- Snapshot preserves internal instance changes outside of DataDrive. The smaller the Snapshot, the faster it is generally to create a new instance from it.

DataDrive and Snapshot require purchasing a storage plan on the Storage Space page. You can allocate capacity between DataDrive and Snapshot according to your actual needs.

### Will data on the instance disk disappear after the instance is released or the rental period ends?

Yes. The instance disk is only valid while the instance is running, and its data is cleared after release.

We recommend storing important data in DataDrive. If you need to retain the environment or installed software, create a Snapshot before releasing the instance. If you do not use platform storage, you can also download the data locally via `scp` or other methods before release.

### What is the price of an H100 GPU?

For H100 GPU pay-as-you-go pricing, please refer to the price displayed on the platform page. For long-term rentals or monthly plans, please [Contact Us](#contact-us) to discuss discounted options.

### Are discounts available for large-volume or long-term rentals?

Yes. For large-volume or long-term rentals, you can contact us through the following channels:

- Email: [support@glows.ai](mailto:support@glows.ai)
- Discord: [https://discord.com/invite/glowsai](https://discord.com/invite/glowsai)
- Line: [https://lin.ee/fHcoDgG](https://lin.ee/fHcoDgG)

### Do I need to pay a subscription fee, setup fee, or minimum usage fee before use?

No. There are no subscription fees, setup fees, or minimum usage fees for standard use cases.

### How are software or platform partners billed?

Billing plans can be evaluated based on usage volume, storage volume, and the partnership model. For agency, resale, or platform partnerships, please [contact the sales team](#contact-us) to discuss a partnership agreement.

## Service Guarantees and Compensation

### Do you provide an SLA?

Yes. The platform currently provides service level commitments primarily for hardware and storage services:

- Core hardware services: 99% availability.
- DataDrive storage services: 99.9% availability.

Specific terms are subject to the official service agreement.

### Are there backup and compensation policies if service is interrupted?

If a rented instance becomes unavailable due to hardware or platform issues, we will verify the duration and cause of the failure as soon as possible, prioritize restoring services and data, and provide compensation as appropriate.

Basic compensation reference:

- Failure for 1-3 hours: 6 hours of compensation.
- Failure for 6-12 hours: 12 hours of compensation.

If a failure has a significant impact, such as data loss or an unrecoverable task interruption, the platform will conduct a further assessment based on the specific circumstances. Except in special cases such as physical hard drive failures, normally stored data will generally not be lost. We recommend storing important data in DataDrive.

### New FAQs test: testing detection of Lark document updates

This is a test.

## Contact Us

If you have any questions or suggestions while using Glows.ai, please contact us by email, Discord, or Line.

**Email:** [support@glows.ai](mailto:support@glows.ai)

**Discord:** [https://discord.com/invite/glowsai](https://discord.com/invite/glowsai)

**Line:** [https://lin.ee/fHcoDgG](https://lin.ee/fHcoDgG)
