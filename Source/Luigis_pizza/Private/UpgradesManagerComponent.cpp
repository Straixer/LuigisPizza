
#include "UpgradesManagerComponent.h"
#include "GameManager.h"


// CONSTRUCTOR

UUpgradesManagerComponent::UUpgradesManagerComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}


// INITIALIZATION

void UUpgradesManagerComponent::BeginPlay()
{
    Super::BeginPlay();


    // INITIAL PIZZAS

    for (const FName& PizzaID : StartingUnlockedPizzaIDs)
    {
        if (!PizzaID.IsNone())
        {
            UnlockedPizzaIDs.Add(PizzaID);
        }
    }


    // INITIAL ITEMS

    for (const FName& ItemID : StartingUnlockedItemIDs)
    {
        if (!ItemID.IsNone())
        {
            UnlockedItemIDs.Add(ItemID);
        }
    }


    // INITIAL VEHICLES

    for (const FName& VehicleID : StartingUnlockedVehicleIDs)
    {
        if (!VehicleID.IsNone())
        {
            UnlockedVehicleIDs.Add(VehicleID);
        }
    }


    // DATA TABLE VALIDATION

    if (!UpgradeDataTable)
    {
        UE_LOG(LogTemp, Error,
            TEXT("UpgradesManagerComponent: UpgradeDataTable is not assigned."));
    }
    else
    {
        UE_LOG(LogTemp, Log,
            TEXT("UpgradesManagerComponent: Initialized successfully."));
    }
}


// --------------------------------------------------
// DATA FUNCTIONS
// --------------------------------------------------


TArray<FName> UUpgradesManagerComponent::GetAllUpgradeIDs() const
{
    if (!UpgradeDataTable)
    {
        return {};
    }

    TArray<FName> Result = UpgradeDataTable->GetRowNames();

    Result.Sort(
        [](const FName& A, const FName& B)
        {
            return A.ToString() < B.ToString();
        }
    );

    return Result;
}


bool UUpgradesManagerComponent::GetUpgradeData(
    FName UpgradeID,
    FUpgradeData& OutData) const
{
    if (!UpgradeDataTable || UpgradeID.IsNone())
    {
        return false;
    }

    const FUpgradeData* Data =
        UpgradeDataTable->FindRow<FUpgradeData>(
            UpgradeID,
            TEXT("GetUpgradeData"),
            false
        );

    if (!Data)
    {
        return false;
    }

    OutData = *Data;

    return true;
}


// --------------------------------------------------
// PURCHASE VALIDATION
// --------------------------------------------------


bool UUpgradesManagerComponent::CanPurchaseUpgrade(
    FName UpgradeID,
    FText& OutReason) const
{
    FUpgradeData Data;

    if (!GetUpgradeData(UpgradeID, Data))
    {
        OutReason = FText::FromString(
            TEXT("La mejora no existe.")
        );

        return false;
    }


    // PURCHASE LIMIT

    const int32 CurrentPurchases =
        GetUpgradePurchaseCount(UpgradeID);

    if (Data.MaxPurchases > 0 &&
        CurrentPurchases >= Data.MaxPurchases)
    {
        OutReason = FText::FromString(
            TEXT("Ya has alcanzado el máximo de compras.")
        );

        return false;
    }


    // REQUIREMENTS

    for (const FName& RequiredID : Data.RequiredUpgradeIDs)
    {
        if (!HasPurchasedUpgrade(RequiredID))
        {
            OutReason = FText::FromString(
                TEXT("Te falta una mejora previa.")
            );

            return false;
        }
    }


    // TYPE VALIDATION

    switch (Data.UpgradeType)
    {

    case EUpgradeType::PizzaUnlock:

        if (Data.UnlockedPizzaIDs.IsEmpty())
        {
            OutReason = FText::FromString(
                TEXT("Esta mejora no tiene pizzas configuradas.")
            );

            return false;
        }

        break;


    case EUpgradeType::VehicleStat:

        if (Data.VehicleUpgradeType == EVehicleUpgradeType::None)
        {
            OutReason = FText::FromString(
                TEXT("Tipo de mejora de vehículo no válido.")
            );

            return false;
        }

        break;


    case EUpgradeType::VehicleUnlock:

        if (Data.VehicleID.IsNone())
        {
            OutReason = FText::FromString(
                TEXT("Falta el ID del vehículo.")
            );

            return false;
        }

        if (IsVehicleUnlocked(Data.VehicleID))
        {
            OutReason = FText::FromString(
                TEXT("Ya tienes ese vehículo.")
            );

            return false;
        }

        break;


    default:

        OutReason = FText::FromString(
            TEXT("Tipo de mejora no válido.")
        );

        return false;
    }


    OutReason = FText::GetEmpty();

    return true;
}


// --------------------------------------------------
// PURCHASE UPGRADE
// --------------------------------------------------


bool UUpgradesManagerComponent::PurchaseUpgrade(
    FName UpgradeID,
    FText& OutReason)
{
    if (!CanPurchaseUpgrade(UpgradeID, OutReason))
    {
        return false;
    }

    FUpgradeData Data;

    if (!GetUpgradeData(UpgradeID, Data))
    {
        OutReason = FText::FromString(
            TEXT("No se han podido leer los datos de la mejora.")
        );

        return false;
    }


    AGameManager* GameManager = Cast<AGameManager>(GetOwner());

    if (!GameManager || !GameManager->SpendMoney(Data.Price))
    {
        OutReason = FText::FromString(
            TEXT("No tienes suficiente dinero.")
        );

        return false;
    }


    // REGISTER PURCHASE

    int32& PurchaseCount =
        UpgradePurchaseCounts.FindOrAdd(UpgradeID);

    PurchaseCount++;


    // APPLY UPGRADE

    switch (Data.UpgradeType)
    {

        // PIZZA UNLOCK

    case EUpgradeType::PizzaUnlock:

        for (const FName& PizzaID : Data.UnlockedPizzaIDs)
        {
            if (PizzaID.IsNone())
            {
                continue;
            }

            if (!UnlockedPizzaIDs.Contains(PizzaID))
            {
                UnlockedPizzaIDs.Add(PizzaID);

                OnPizzaUnlocked.Broadcast(PizzaID);
            }
        }


        // UNLOCK INGREDIENTS / ITEMS

        for (const FName& ItemID : Data.UnlockedItemIDs)
        {
            if (!ItemID.IsNone())
            {
                UnlockedItemIDs.Add(ItemID);
            }
        }

        break;


        // VEHICLE STAT UPGRADE

    case EUpgradeType::VehicleStat:

        OnVehicleUpgradePurchased.Broadcast(
            UpgradeID,
            Data.VehicleUpgradeType,
            Data.EffectValue,
            PurchaseCount
        );

        break;


        // VEHICLE UNLOCK

    case EUpgradeType::VehicleUnlock:

        UnlockedVehicleIDs.Add(Data.VehicleID);

        OnVehicleUnlocked.Broadcast(Data.VehicleID);

        break;

    }


    // GENERAL NOTIFICATION

    OnUpgradePurchased.Broadcast(
        UpgradeID,
        PurchaseCount
    );


    OutReason = FText::GetEmpty();


    UE_LOG(LogTemp, Log,
        TEXT("Upgrade purchased: %s | Purchase count: %d"),
        *UpgradeID.ToString(),
        PurchaseCount
    );

    return true;
}


// --------------------------------------------------
// PURCHASE STATUS
// --------------------------------------------------


bool UUpgradesManagerComponent::HasPurchasedUpgrade(
    FName UpgradeID) const
{
    return GetUpgradePurchaseCount(UpgradeID) > 0;
}


int32 UUpgradesManagerComponent::GetUpgradePurchaseCount(
    FName UpgradeID) const
{
    const int32* Count =
        UpgradePurchaseCounts.Find(UpgradeID);

    return Count ? *Count : 0;
}


// --------------------------------------------------
// PIZZAS
// --------------------------------------------------


TArray<FName> UUpgradesManagerComponent::GetUnlockedPizzas() const
{
    TArray<FName> Result;

    for (const FName& PizzaID : UnlockedPizzaIDs)
    {
        Result.Add(PizzaID);
    }

    Result.Sort(
        [](const FName& A, const FName& B)
        {
            return A.ToString() < B.ToString();
        }
    );

    return Result;
}


bool UUpgradesManagerComponent::IsPizzaUnlocked(
    FName PizzaID) const
{
    return UnlockedPizzaIDs.Contains(PizzaID);
}


// --------------------------------------------------
// ITEMS
// --------------------------------------------------


TArray<FName> UUpgradesManagerComponent::GetUnlockedItemIDs() const
{
    TArray<FName> Result;

    for (const FName& ItemID : UnlockedItemIDs)
    {
        Result.Add(ItemID);
    }

    Result.Sort(
        [](const FName& A, const FName& B)
        {
            return A.ToString() < B.ToString();
        }
    );

    return Result;
}


bool UUpgradesManagerComponent::IsItemUnlocked(
    FName ItemID) const
{
    return UnlockedItemIDs.Contains(ItemID);
}


// --------------------------------------------------
// VEHICLES
// --------------------------------------------------


TArray<FName> UUpgradesManagerComponent::GetUnlockedVehicleIDs() const
{
    TArray<FName> Result;

    for (const FName& VehicleID : UnlockedVehicleIDs)
    {
        Result.Add(VehicleID);
    }

    Result.Sort(
        [](const FName& A, const FName& B)
        {
            return A.ToString() < B.ToString();
        }
    );

    return Result;
}


bool UUpgradesManagerComponent::IsVehicleUnlocked(
    FName VehicleID) const
{
    return UnlockedVehicleIDs.Contains(VehicleID);
}


// --------------------------------------------------
// VEHICLE UPGRADE TOTAL
// --------------------------------------------------


float UUpgradesManagerComponent::GetVehicleUpgradeTotal(
    EVehicleUpgradeType UpgradeType) const
{
    if (!UpgradeDataTable)
    {
        return 0.0f;
    }

    float Total = 0.0f;

    const TArray<FName> UpgradeIDs = GetAllUpgradeIDs();

    for (const FName& UpgradeID : UpgradeIDs)
    {
        FUpgradeData Data;

        if (!GetUpgradeData(UpgradeID, Data))
        {
            continue;
        }

        if (Data.UpgradeType != EUpgradeType::VehicleStat)
        {
            continue;
        }

        if (Data.VehicleUpgradeType != UpgradeType)
        {
            continue;
        }


        const int32 PurchaseCount =
            GetUpgradePurchaseCount(UpgradeID);

        Total += Data.EffectValue * PurchaseCount;
    }

    return Total;
}
