#include <Ice/Ice.h>
#include "Reservas.h"

#include <iostream>
#include <map>
#include <mutex>
#include <set>
#include <string>
#include <utility>

// El titular se guarda en el servidor y no se incluye en la consulta.
struct Reserva
{
    std::string idEstudiante;
};

class ServicioReservasI : public ReservaLab::ServicioReservas
{
    using Clave = std::pair<std::string, std::string>; // Sala y hora de inicio.
    const std::set<Clave> bloques = {
        {"Sala 01", "09:00"}, {"Sala 01", "10:00"},
        {"Sala 02", "09:00"}, {"Sala 02", "10:00"}
    };

    // Solo almacenamos las reservas activas. Si falta la clave, el bloque está libre.
    std::map<Clave, Reserva> reservas;
    std::mutex mutexReservas;

public:
    // RF01. Todos los bloques de la lista corresponden al mismo instante.
    ReservaLab::ListaBloques consultarDisponibilidad(const Ice::Current&) override
    {
        std::lock_guard<std::mutex> bloqueo(mutexReservas);
        ReservaLab::ListaBloques lista;
        for (const auto& clave : bloques)
        {
            bool libre = reservas.count(clave) == 0;
            lista.push_back({clave.first, clave.second, libre});
        }
        return lista;
    }

    // RF02. Una clave solo puede tener una reserva, incluso con dos clientes.
    std::string reservar(const std::string& sala, const std::string& hora,
                         const std::string& idEstudiante, const Ice::Current&) override
    {
        const Clave clave{sala, hora};
        if (bloques.count(clave) == 0)
            return "El bloque solicitado no existe.";
        if (idEstudiante.find_first_not_of(" \t\r\n") == std::string::npos)
            return "El ID del estudiante es obligatorio.";

        std::lock_guard<std::mutex> bloqueo(mutexReservas);
        const bool creada = reservas.emplace(clave, Reserva{idEstudiante}).second;
        if (!creada)
            return "El bloque ya está reservado.";

        std::cout << "Reserva confirmada: " << sala << " " << hora << std::endl;
        return "Reserva realizada correctamente.";
    }

    // RF03. Comprobar el titular y liberar el bloque bajo el mismo bloqueo.
    std::string cancelar(const std::string& sala, const std::string& hora,
                         const std::string& idEstudiante, const Ice::Current&) override
    {
        const Clave clave{sala, hora};
        if (bloques.count(clave) == 0)
            return "El bloque solicitado no existe.";

        std::lock_guard<std::mutex> bloqueo(mutexReservas);
        auto reserva = reservas.find(clave);
        if (reserva == reservas.end())
            return "El bloque no tiene una reserva activa.";
        if (reserva->second.idEstudiante != idEstudiante)
            return "El ID no corresponde al titular de la reserva.";

        reservas.erase(reserva);
        std::cout << "Reserva cancelada: " << sala << " " << hora << std::endl;
        return "Reserva cancelada correctamente.";
    }
};

int main(int argc, char* argv[])
{
    try
    {
        Ice::CommunicatorHolder ice(argc, argv);
        // Dos hilos permiten atender solicitudes simultáneas en la demostración.
        ice->getProperties()->setProperty("ReservaLabAdapter.ThreadPool.Size", "2");
        Ice::ObjectAdapterPtr adapter = ice->createObjectAdapterWithEndpoints(
            "ReservaLabAdapter", "tcp -h 127.0.0.1 -p 10000");

        Ice::ObjectPtr servant = new ServicioReservasI;
        adapter->add(servant, Ice::stringToIdentity("ReservaLab"));
        adapter->activate();
        std::cout << "ReservaLab (C++) listo en el puerto 10000." << std::endl;
        ice->waitForShutdown();
    }
    catch (const std::exception& error)
    {
        std::cerr << error.what() << std::endl;
        return 1;
    }
    return 0;
}
