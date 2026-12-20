FROM mcr.microsoft.com/dotnet/aspnet:10.0@sha256:48d998547a4ababd526e52f9d11420393ca8671648025978813ec7f46feae8b4
WORKDIR /app
COPY . .
USER $APP_UID
ENTRYPOINT ["dotnet","Iaq.Publisher.dll","--host","mosquitto","--port","8883","--secrets","/devices.json","--ca","/ca.crt"]
