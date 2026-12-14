# Backend HRM (.NET 9) - dùng để deploy lên Render / bất kỳ host Docker nào.
# Build:  docker build -t hrm-api .
# Run:    docker run -p 10000:10000 -e ConnectionStrings__Default="..." -e Jwt__Key="..." hrm-api

FROM mcr.microsoft.com/dotnet/sdk:9.0 AS build
WORKDIR /src
COPY DeTaiNhanSu/DeTaiNhanSu.csproj DeTaiNhanSu/
RUN dotnet restore DeTaiNhanSu/DeTaiNhanSu.csproj
COPY DeTaiNhanSu/ DeTaiNhanSu/
RUN dotnet publish DeTaiNhanSu/DeTaiNhanSu.csproj -c Release -o /app/publish /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:9.0 AS final
WORKDIR /app
# Image Debian đã có ICU + tzdata nên "SE Asia Standard Time" vẫn chạy được trên Linux.
# QuestPDF (xuất PDF) dùng font "Arial": fonts-liberation có Liberation Sans thay thế Arial (hỗ trợ tiếng Việt).
RUN apt-get update \
    && apt-get install -y --no-install-recommends fontconfig fonts-liberation fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
COPY --from=build /app/publish .
# Render mặc định gửi traffic vào cổng 10000
ENV ASPNETCORE_HTTP_PORTS=10000 \
    ASPNETCORE_ENVIRONMENT=Production \
    TZ=Asia/Ho_Chi_Minh
EXPOSE 10000
ENTRYPOINT ["dotnet", "DeTaiNhanSu.dll"]
