FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src
COPY backend/Iaq.Api/Iaq.Api.csproj backend/Iaq.Api/
RUN dotnet restore backend/Iaq.Api/Iaq.Api.csproj
COPY backend/Iaq.Api/ backend/Iaq.Api/
RUN dotnet publish backend/Iaq.Api/Iaq.Api.csproj -c Release -o /out --no-restore
FROM mcr.microsoft.com/dotnet/aspnet:10.0
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /out .
RUN mkdir -p /var/lib/iaq/keys && chown -R $APP_UID:$APP_UID /var/lib/iaq
USER $APP_UID
EXPOSE 8443
ENTRYPOINT ["dotnet","Iaq.Api.dll"]


