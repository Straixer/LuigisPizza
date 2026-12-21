#include "PizzaActor.h"
#include "Components/TextRenderComponent.h"
#include "Pizza.h"
#include "Kismet/GameplayStatics.h"

APizzaActor::APizzaActor()
{
	PrimaryActorTick.bCanEverTick = true;
	// Sin CreateDefaultSubobject: los componentes viven en el Blueprint
}

void APizzaActor::BeginPlay()
{
	Super::BeginPlay();
	pizza = NewObject<UPizza>(this);
	NameText = FindComponentByClass<UTextRenderComponent>();
	UpdateNameText();
}

void APizzaActor::Tick(float DeltaTime)
{
	Super::Tick(DeltaTime);
	if (!NameText) return;

	if (APlayerCameraManager* Cam = UGameplayStatics::GetPlayerCameraManager(this, 0))
	{
		const FRotator Look = (Cam->GetCameraLocation() - NameText->GetComponentLocation()).Rotation();
		NameText->SetWorldRotation(FRotator(0.f, Look.Yaw, 0.f));
	}
}

FName APizzaActor::GetPizzaName()
{
	return pizza ? pizza->GetPizzaName() : NAME_None;
}

void APizzaActor::SetPizza(UPizza* NewPizza)
{
	pizza = NewPizza;
	UpdateNameText();
}

void APizzaActor::UpdateNameText()
{
	if (NameText && pizza)
	{
		NameText->SetText(FText::FromName(pizza->GetPizzaName()));
	}
}